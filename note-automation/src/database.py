"""
記事データベース管理
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
import config


class ArticleDatabase:
    """記事データベースを管理するクラス"""

    def __init__(self, db_path: str = config.ARTICLES_DB):
        self.db_path = db_path
        self._ensure_db_exists()

    def _ensure_db_exists(self):
        """データベースファイルが存在しない場合は作成"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        if not os.path.exists(self.db_path):
            self._save_data([])

    def _load_data(self) -> List[Dict]:
        """データベースから全記事を読み込み"""
        with open(self.db_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_data(self, data: List[Dict]):
        """データベースに全記事を保存"""
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_article(self, article: Dict) -> str:
        """
        新しい記事を追加

        Args:
            article: 記事データ（title, summary, content, keywords, etc.）

        Returns:
            記事ID
        """
        articles = self._load_data()

        # 記事IDを生成
        article_id = f"article_{len(articles) + 1:04d}"

        # タイムスタンプを追加
        article_data = {
            "id": article_id,
            "created_at": datetime.now().isoformat(),
            **article
        }

        articles.append(article_data)
        self._save_data(articles)

        return article_id

    def get_all_articles(self) -> List[Dict]:
        """全記事を取得"""
        return self._load_data()

    def get_article_by_id(self, article_id: str) -> Optional[Dict]:
        """IDで記事を取得"""
        articles = self._load_data()
        for article in articles:
            if article.get("id") == article_id:
                return article
        return None

    def get_recent_articles(self, limit: int = 10) -> List[Dict]:
        """最新の記事を取得"""
        articles = self._load_data()
        return sorted(articles, key=lambda x: x.get("created_at", ""), reverse=True)[:limit]

    def search_by_keyword(self, keyword: str) -> List[Dict]:
        """キーワードで記事を検索"""
        articles = self._load_data()
        results = []
        keyword_lower = keyword.lower()

        for article in articles:
            # タイトル、キーワード、要約から検索
            if (keyword_lower in article.get("title", "").lower() or
                keyword_lower in " ".join(article.get("keywords", [])).lower() or
                keyword_lower in article.get("summary", "").lower()):
                results.append(article)

        return results


class TopicDatabase:
    """トピックデータベースを管理するクラス"""

    def __init__(self, db_path: str = config.TOPICS_DB):
        self.db_path = db_path
        self._ensure_db_exists()

    def _ensure_db_exists(self):
        """データベースファイルが存在しない場合は作成"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        if not os.path.exists(self.db_path):
            self._save_data([])

    def _load_data(self) -> List[Dict]:
        """データベースから全トピックを読み込み"""
        with open(self.db_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _save_data(self, data: List[Dict]):
        """データベースに全トピックを保存"""
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def add_topics(self, topics: List[Dict]):
        """新しいトピックを追加"""
        existing_topics = self._load_data()

        # 重複チェック
        existing_titles = {t.get("title") for t in existing_topics}
        new_topics = [t for t in topics if t.get("title") not in existing_titles]

        # タイムスタンプを追加
        for topic in new_topics:
            topic["collected_at"] = datetime.now().isoformat()
            topic["used"] = False

        existing_topics.extend(new_topics)
        self._save_data(existing_topics)

        return len(new_topics)

    def get_unused_topics(self, limit: int = 10) -> List[Dict]:
        """未使用のトピックを取得"""
        topics = self._load_data()
        unused = [t for t in topics if not t.get("used", False)]
        return unused[:limit]

    def mark_as_used(self, topic_title: str):
        """トピックを使用済みにマーク"""
        topics = self._load_data()
        for topic in topics:
            if topic.get("title") == topic_title:
                topic["used"] = True
                break
        self._save_data(topics)
