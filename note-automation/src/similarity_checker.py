"""
類似性チェックモジュール
"""
import anthropic
import requests
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import config
from src.database import ArticleDatabase


class SimilarityChecker:
    """記事の類似性をチェックするクラス"""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.db = ArticleDatabase()

    def check_similarity_with_own_articles(
        self,
        new_article: Dict
    ) -> Dict:
        """
        自分の過去記事との類似性をチェック（中級版）

        Args:
            new_article: 新しい記事データ

        Returns:
            類似性チェックの結果
        """
        past_articles = self.db.get_all_articles()

        if not past_articles:
            return {
                "similar_articles": [],
                "max_similarity": 0,
                "warning": False,
                "message": "過去記事が存在しないため、比較をスキップしました。"
            }

        # 類似記事を探す
        similar_articles = []

        for past_article in past_articles:
            # タイトルとキーワードの類似度をチェック
            title_similarity = self._check_title_similarity(
                new_article["title"],
                past_article["title"]
            )

            keyword_overlap = self._check_keyword_overlap(
                new_article["keywords"],
                past_article["keywords"]
            )

            # 要約の類似度をチェック（Claude APIを使用）
            content_similarity = self._check_content_similarity(
                new_article["summary"],
                past_article["summary"]
            )

            # 総合類似度を計算
            total_similarity = (
                title_similarity * 0.3 +
                keyword_overlap * 0.2 +
                content_similarity * 0.5
            )

            if total_similarity > 0.3:  # 30%以上の類似度で記録
                similar_articles.append({
                    "article_id": past_article["id"],
                    "title": past_article["title"],
                    "total_similarity": total_similarity,
                    "title_similarity": title_similarity,
                    "keyword_overlap": keyword_overlap,
                    "content_similarity": content_similarity,
                    "created_at": past_article.get("created_at", "")
                })

        # 類似度でソート
        similar_articles.sort(key=lambda x: x["total_similarity"], reverse=True)

        # 警告判定
        max_similarity = similar_articles[0]["total_similarity"] * 100 if similar_articles else 0
        warning = max_similarity >= config.SIMILARITY_THRESHOLD

        result = {
            "similar_articles": similar_articles[:5],  # 上位5件
            "max_similarity": max_similarity,
            "warning": warning,
            "message": self._generate_similarity_message(similar_articles, warning)
        }

        # 差別化ポイントを提案（類似度が高い場合）
        if warning and similar_articles:
            result["differentiation_points"] = self._suggest_differentiation(
                new_article,
                similar_articles[0]
            )

        return result

    def check_similarity_with_web(
        self,
        title: str,
        keywords: List[str],
        check_content: bool = False
    ) -> Dict:
        """
        世の中の記事との類似性をチェック（標準版）

        Args:
            title: 記事タイトル
            keywords: キーワードリスト
            check_content: 本文の詳細チェックを行うか（コストがかかる）

        Returns:
            類似性チェックの結果
        """
        if not config.GOOGLE_API_KEY or not config.GOOGLE_CSE_ID:
            return {
                "web_similar_articles": [],
                "warning": False,
                "message": "Google API設定がないため、Web検索をスキップしました。"
            }

        # Google Custom Searchで検索
        search_results = self._google_search(title, keywords)

        similar_articles = []

        for result in search_results:
            # タイトルの類似度をチェック
            title_similarity = self._check_title_similarity(
                title,
                result["title"]
            )

            article_info = {
                "title": result["title"],
                "url": result["url"],
                "snippet": result.get("snippet", ""),
                "title_similarity": title_similarity
            }

            # 必要に応じて本文も取得・比較
            if check_content and title_similarity > 0.5:
                try:
                    content = self._fetch_web_content(result["url"])
                    content_similarity = self._check_content_similarity(
                        title,  # 新記事の要約の代わりにタイトルを使用
                        content[:500]  # 冒頭500文字
                    )
                    article_info["content_similarity"] = content_similarity
                    article_info["total_similarity"] = (
                        title_similarity * 0.4 + content_similarity * 0.6
                    )
                except Exception as e:
                    article_info["content_similarity"] = None
                    article_info["total_similarity"] = title_similarity
            else:
                article_info["total_similarity"] = title_similarity

            if article_info["total_similarity"] > 0.3:
                similar_articles.append(article_info)

        # 類似度でソート
        similar_articles.sort(key=lambda x: x["total_similarity"], reverse=True)

        max_similarity = similar_articles[0]["total_similarity"] * 100 if similar_articles else 0
        warning = max_similarity >= 0.8 * 100  # Web記事は80%以上で警告

        return {
            "web_similar_articles": similar_articles[:5],
            "max_similarity": max_similarity,
            "warning": warning,
            "message": self._generate_web_similarity_message(similar_articles, warning)
        }

    def _check_title_similarity(self, title1: str, title2: str) -> float:
        """
        タイトルの類似度をチェック（簡易版）

        Returns:
            類似度（0.0 - 1.0）
        """
        # 簡易的な類似度計算（共通する単語の割合）
        words1 = set(title1.replace("　", " ").split())
        words2 = set(title2.replace("　", " ").split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union) if union else 0.0

    def _check_keyword_overlap(self, keywords1: List[str], keywords2: List[str]) -> float:
        """
        キーワードの重複率をチェック

        Returns:
            重複率（0.0 - 1.0）
        """
        if not keywords1 or not keywords2:
            return 0.0

        set1 = set(keywords1)
        set2 = set(keywords2)

        intersection = set1.intersection(set2)
        union = set1.union(set2)

        return len(intersection) / len(union) if union else 0.0

    def _check_content_similarity(self, content1: str, content2: str) -> float:
        """
        本文の類似度をClaude APIでチェック

        Returns:
            類似度（0.0 - 1.0）
        """
        prompt = f"""以下の2つの文章の内容の類似度を0.0〜1.0の数値で評価してください。

【評価基準】
- 1.0: ほぼ同じ内容
- 0.7-0.9: 非常に似ている（表現は違うが本質的に同じことを言っている）
- 0.4-0.6: 部分的に似ている（共通するテーマはあるが異なる視点）
- 0.1-0.3: わずかに関連
- 0.0: 全く関連なし

【文章1】
{content1[:500]}

【文章2】
{content2[:500]}

数値のみを出力してください（例: 0.75）"""

        try:
            message = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=10,
                temperature=0.1,
                messages=[{"role": "user", "content": prompt}]
            )

            similarity_str = message.content[0].text.strip()
            # 数値を抽出
            import re
            match = re.search(r'0\.\d+|1\.0|0|1', similarity_str)
            if match:
                return float(match.group())
            else:
                return 0.0

        except Exception as e:
            print(f"類似度チェックエラー: {e}")
            return 0.0

    def _google_search(self, title: str, keywords: List[str]) -> List[Dict]:
        """
        Google Custom Search APIで検索

        Returns:
            検索結果のリスト
        """
        try:
            from googleapiclient.discovery import build

            service = build("customsearch", "v1", developerKey=config.GOOGLE_API_KEY)

            # 検索クエリを構築
            query = f"{title} {' '.join(keywords[:3])}"

            result = service.cse().list(
                q=query,
                cx=config.GOOGLE_CSE_ID,
                num=config.GOOGLE_SEARCH_RESULTS,
                lr="lang_ja"  # 日本語の結果のみ
            ).execute()

            search_results = []
            for item in result.get("items", []):
                search_results.append({
                    "title": item.get("title", ""),
                    "url": item.get("link", ""),
                    "snippet": item.get("snippet", "")
                })

            return search_results

        except Exception as e:
            print(f"Google検索エラー: {e}")
            return []

    def _fetch_web_content(self, url: str) -> str:
        """
        Webページの本文を取得

        Args:
            url: URL

        Returns:
            本文テキスト
        """
        try:
            response = requests.get(url, timeout=10, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'lxml')

            # scriptやstyleタグを削除
            for script in soup(["script", "style"]):
                script.decompose()

            # テキストを抽出
            text = soup.get_text()

            # 空白を整理
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)

            return text

        except Exception as e:
            print(f"Web取得エラー ({url}): {e}")
            return ""

    def _generate_similarity_message(
        self,
        similar_articles: List[Dict],
        warning: bool
    ) -> str:
        """自分の過去記事との類似性に関するメッセージを生成"""
        if not similar_articles:
            return "✅ 過去記事との類似性は低いです。問題ありません。"

        top_article = similar_articles[0]
        similarity_pct = top_article["total_similarity"] * 100

        if warning:
            return (
                f"⚠️ 警告: 過去記事「{top_article['title']}」と{similarity_pct:.1f}%の類似性があります。\n"
                f"   差別化を推奨します。"
            )
        else:
            return (
                f"ℹ️ 情報: 過去記事「{top_article['title']}」と{similarity_pct:.1f}%の類似性がありますが、"
                f"許容範囲内です。"
            )

    def _generate_web_similarity_message(
        self,
        similar_articles: List[Dict],
        warning: bool
    ) -> str:
        """Web記事との類似性に関するメッセージを生成"""
        if not similar_articles:
            return "✅ Web上の記事との類似性は低いです。問題ありません。"

        top_article = similar_articles[0]
        similarity_pct = top_article["total_similarity"] * 100

        if warning:
            return (
                f"⚠️ 警告: Web記事「{top_article['title']}」と{similarity_pct:.1f}%の類似性があります。\n"
                f"   URL: {top_article['url']}"
            )
        else:
            return (
                f"ℹ️ 情報: Web記事「{top_article['title']}」と{similarity_pct:.1f}%の類似性がありますが、"
                f"許容範囲内です。"
            )

    def _suggest_differentiation(
        self,
        new_article: Dict,
        similar_article: Dict
    ) -> List[str]:
        """
        差別化ポイントを提案

        Args:
            new_article: 新しい記事
            similar_article: 類似している過去記事

        Returns:
            差別化ポイントのリスト
        """
        prompt = f"""以下の2つの記事は似ています。新しい記事を差別化するための具体的なポイントを3つ提案してください。

【新しい記事】
タイトル: {new_article['title']}
要約: {new_article['summary']}

【類似している過去記事】
タイトル: {similar_article['title']}
要約: {similar_article.get('summary', '（要約なし）')}

【出力形式】
1. [差別化ポイント1]
2. [差別化ポイント2]
3. [差別化ポイント3]

具体的で実践的な提案をしてください。"""

        try:
            message = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=500,
                temperature=0.8,
                messages=[{"role": "user", "content": prompt}]
            )

            response = message.content[0].text.strip()

            # 番号付きリストをパース
            points = []
            for line in response.split('\n'):
                line = line.strip()
                if line and any(line.startswith(f"{i}.") for i in range(1, 10)):
                    point = line.split('.', 1)[1].strip()
                    points.append(point)

            return points[:3]  # 最大3つ

        except Exception as e:
            print(f"差別化ポイント生成エラー: {e}")
            return []


if __name__ == "__main__":
    # テスト実行
    checker = SimilarityChecker()

    # テスト用の記事
    test_article = {
        "title": "副業で月5万円稼ぐ具体的な方法",
        "keywords": ["副業", "在宅ワーク", "初心者"],
        "summary": "忙しい会社員でも無理なく始められる副業について解説します。"
    }

    print("=== 類似性チェックテスト ===\n")
    result = checker.check_similarity_with_own_articles(test_article)
    print(result["message"])
