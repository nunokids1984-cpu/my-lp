"""
記事生成モジュール
"""
import anthropic
from typing import Dict, Optional
import config


class ArticleGenerator:
    """note記事を生成するクラス"""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    def generate_article(
        self,
        title: str,
        keywords: list,
        description: str = "",
        price: int = config.DEFAULT_PRICE
    ) -> Dict:
        """
        トピックから記事を生成

        Args:
            title: 記事タイトル
            keywords: キーワードリスト
            description: トピックの説明
            price: 有料部分の価格

        Returns:
            生成された記事データ
        """
        # 記事本文を生成
        full_content = self._generate_full_content(title, keywords, description, price)

        # 無料部分と有料部分に分割
        free_part, paid_part, split_point = self._split_content(full_content)

        # 要約を生成
        summary = self._generate_summary(title, free_part)

        return {
            "title": title,
            "keywords": keywords,
            "summary": summary,
            "free_content": free_part,
            "paid_content": paid_part,
            "full_content": full_content,
            "price": price,
            "split_point": split_point
        }

    def _generate_full_content(
        self,
        title: str,
        keywords: list,
        description: str,
        price: int
    ) -> str:
        """記事本文を生成"""
        prompt = self._build_article_prompt(title, keywords, description, price)

        message = self.client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=config.CLAUDE_MAX_TOKENS,
            temperature=0.8,
            messages=[{"role": "user", "content": prompt}]
        )

        return message.content[0].text.strip()

    def _build_article_prompt(
        self,
        title: str,
        keywords: list,
        description: str,
        price: int
    ) -> str:
        """記事生成用のプロンプトを構築"""
        keywords_str = "、".join(keywords)

        return f"""あなたはnote記事の執筆を手伝うプロのライターです。

以下の条件で高品質なnote記事を執筆してください：

【記事情報】
- タイトル: {title}
- キーワード: {keywords_str}
- 説明: {description if description else "なし"}
- 有料部分の価格: {price}円

【執筆条件】
1. **文体**: 親しみやすく、でもプロフェッショナル。「です・ます」調で。
2. **構成**: 問題提起 → 共感 → 解決策の提示 → 具体例 → まとめ
3. **長さ**: 3000-4000文字程度（noteの有料記事として適切な長さ）
4. **読みやすさ**:
   - 段落は短く（3-4行程度）
   - 箇条書きを適度に使用
   - 見出しを効果的に使う（##、###を使用）
5. **オリジナリティ**:
   - よくある一般論ではなく、具体的で実用的な内容
   - 架空の体験談や事例を交える
   - 数字や具体的なステップを含める
6. **有料部分への誘導**:
   - 無料部分で興味を引きつつ、最も価値ある情報は有料部分に
   - 無料部分の最後に「ここから有料部分」というマーカーを入れる
   - マーカーは「---PAYWALL---」という文字列で明示

【記事の流れ（推奨構成）】
## はじめに
（読者の悩みに共感、問題提起）

## [メインテーマ]の基本
（基礎知識、なぜこれが重要か）

## よくある失敗パターン
（読者が陥りがちな問題）

## 具体的な解決策
（ここまでが無料部分、次から有料）

---PAYWALL---

## 実践的な3つのステップ
（最も価値のある具体的な方法論）

## 成功事例と具体例
（架空でもリアリティのある事例）

## まとめ：今日から始められること
（行動を促す）

【注意事項】
- 既存の有名な記事の模倣にならないよう、独自の視点を入れる
- 抽象的な内容ではなく、具体的で実践的な内容にする
- 読者が「{price}円払う価値がある」と思える情報を提供する
- SEOを意識してキーワードを自然に含める

それでは記事を執筆してください。必ず「---PAYWALL---」マーカーを含めてください。"""

    def _split_content(self, full_content: str) -> tuple:
        """
        記事を無料部分と有料部分に分割

        Returns:
            (free_part, paid_part, split_point)
        """
        # PAYWALLマーカーで分割
        if "---PAYWALL---" in full_content:
            parts = full_content.split("---PAYWALL---", 1)
            free_part = parts[0].strip()
            paid_part = parts[1].strip() if len(parts) > 1 else ""
            split_point = "explicit"  # 明示的な分割
        else:
            # マーカーがない場合は文字数で分割
            split_index = int(len(full_content) * config.FREE_CONTENT_RATIO)
            # 段落の切れ目を探す
            split_index = self._find_paragraph_break(full_content, split_index)

            free_part = full_content[:split_index].strip()
            paid_part = full_content[split_index:].strip()
            split_point = "auto"  # 自動分割

        return free_part, paid_part, split_point

    def _find_paragraph_break(self, text: str, target_index: int) -> int:
        """
        指定位置に近い段落の切れ目を探す

        Args:
            text: 全文
            target_index: 目標分割位置

        Returns:
            実際の分割位置
        """
        # 目標位置の前後100文字の範囲で段落の切れ目（\n\n）を探す
        search_start = max(0, target_index - 100)
        search_end = min(len(text), target_index + 100)
        search_text = text[search_start:search_end]

        # \n\nを探す
        paragraph_breaks = [i for i, char in enumerate(search_text) if search_text[i:i+2] == '\n\n']

        if paragraph_breaks:
            # 目標位置に最も近い段落の切れ目を選ぶ
            target_in_search = target_index - search_start
            closest_break = min(paragraph_breaks, key=lambda x: abs(x - target_in_search))
            return search_start + closest_break + 2  # \n\nの後
        else:
            # 段落の切れ目がなければ、\nを探す
            newlines = [i for i, char in enumerate(search_text) if char == '\n']
            if newlines:
                target_in_search = target_index - search_start
                closest_newline = min(newlines, key=lambda x: abs(x - target_in_search))
                return search_start + closest_newline + 1
            else:
                # それもなければ目標位置をそのまま返す
                return target_index

    def _generate_summary(self, title: str, free_content: str) -> str:
        """
        記事の要約を生成（類似性チェック用）

        Args:
            title: タイトル
            free_content: 無料部分の内容

        Returns:
            要約文（200文字程度）
        """
        prompt = f"""以下の記事の要約を200文字程度で作成してください。

【タイトル】
{title}

【本文（抜粋）】
{free_content[:1000]}

要約は記事の主要なポイントを簡潔にまとめてください。"""

        message = self.client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=300,
            temperature=0.3,
            messages=[{"role": "user", "content": prompt}]
        )

        return message.content[0].text.strip()

    def regenerate_with_differentiation(
        self,
        title: str,
        keywords: list,
        description: str,
        differentiation_points: list,
        price: int = config.DEFAULT_PRICE
    ) -> Dict:
        """
        差別化ポイントを考慮して記事を再生成

        Args:
            title: 記事タイトル
            keywords: キーワードリスト
            description: トピックの説明
            differentiation_points: 差別化すべきポイント
            price: 有料部分の価格

        Returns:
            生成された記事データ
        """
        keywords_str = "、".join(keywords)
        diff_points_str = "\n".join([f"- {point}" for point in differentiation_points])

        prompt = f"""あなたはnote記事の執筆を手伝うプロのライターです。

以下の条件で、**既存記事と差別化した**高品質なnote記事を執筆してください：

【記事情報】
- タイトル: {title}
- キーワード: {keywords_str}
- 説明: {description if description else "なし"}
- 有料部分の価格: {price}円

【重要：差別化ポイント】
既存の類似記事と以下の点で差別化してください：
{diff_points_str}

【執筆条件】
（前述の条件と同じ...）
- 親しみやすい「です・ます」調
- 3000-4000文字程度
- 具体的で実践的な内容
- 「---PAYWALL---」マーカーで無料/有料部分を分ける

特に、上記の差別化ポイントを意識して、独自性の高い記事を執筆してください。"""

        message = self.client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=config.CLAUDE_MAX_TOKENS,
            temperature=0.9,  # より高い創造性
            messages=[{"role": "user", "content": prompt}]
        )

        full_content = message.content[0].text.strip()
        free_part, paid_part, split_point = self._split_content(full_content)
        summary = self._generate_summary(title, free_part)

        return {
            "title": title,
            "keywords": keywords,
            "summary": summary,
            "free_content": free_part,
            "paid_content": paid_part,
            "full_content": full_content,
            "price": price,
            "split_point": split_point,
            "differentiation_applied": True
        }


if __name__ == "__main__":
    # テスト実行
    generator = ArticleGenerator()

    print("=== 記事生成テスト ===\n")
    article = generator.generate_article(
        title="副業で月5万円稼ぐ具体的な3つの方法",
        keywords=["副業", "在宅ワーク", "初心者"],
        description="忙しい会社員でも無理なく始められる副業を具体的に解説"
    )

    print(f"タイトル: {article['title']}")
    print(f"要約: {article['summary']}")
    print(f"\n無料部分の長さ: {len(article['free_content'])}文字")
    print(f"有料部分の長さ: {len(article['paid_content'])}文字")
    print(f"合計: {len(article['full_content'])}文字")
