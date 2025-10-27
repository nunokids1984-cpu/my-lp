#!/usr/bin/env python3
"""
Note自動化システム - メインスクリプト
"""
import sys
import os

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from src.topic_collector import TopicCollector
from src.article_generator import ArticleGenerator
from src.similarity_checker import SimilarityChecker
from src.formatter import NoteFormatter
from src.database import ArticleDatabase, TopicDatabase


class NoteAutomation:
    """Note自動化システムのメインクラス"""

    def __init__(self):
        self.topic_collector = TopicCollector()
        self.article_generator = ArticleGenerator()
        self.similarity_checker = SimilarityChecker()
        self.formatter = NoteFormatter()
        self.article_db = ArticleDatabase()
        self.topic_db = TopicDatabase()

    def generate_topics(self, category: str = "汎用", count: int = 10):
        """トピック候補を生成"""
        print(f"\n{'='*60}")
        print(f"トピック生成中... (カテゴリ: {category}, 件数: {count})")
        print(f"{'='*60}\n")

        topics = self.topic_collector.generate_topics(category, count)

        print(f"✅ {len(topics)}件のトピックを生成しました:\n")

        for i, topic in enumerate(topics, 1):
            print(f"{i}. {topic['title']}")
            print(f"   キーワード: {', '.join(topic['keywords'])}")
            print(f"   説明: {topic['description']}\n")

        # データベースに保存
        saved_count = self.topic_db.add_topics(topics)
        print(f"💾 {saved_count}件の新しいトピックをデータベースに保存しました。\n")

        return topics

    def generate_article_from_topic(
        self,
        title: str,
        keywords: list,
        description: str = "",
        price: int = config.DEFAULT_PRICE,
        check_web: bool = False
    ):
        """トピックから記事を生成"""
        print(f"\n{'='*60}")
        print(f"記事生成中...")
        print(f"タイトル: {title}")
        print(f"{'='*60}\n")

        # 記事を生成
        article = self.article_generator.generate_article(
            title=title,
            keywords=keywords,
            description=description,
            price=price
        )

        print(f"✅ 記事生成完了 ({len(article['full_content'])}文字)\n")

        # 類似性チェック
        print("🔍 類似性チェック中...\n")

        # 1. 自分の過去記事との比較（中級版）
        own_similarity = self.similarity_checker.check_similarity_with_own_articles(article)
        print(f"【自分の過去記事との比較】")
        print(f"  {own_similarity['message']}")

        if own_similarity['similar_articles']:
            print(f"  類似度上位3件:")
            for sim_article in own_similarity['similar_articles'][:3]:
                print(f"    - {sim_article['title']} ({sim_article['total_similarity']*100:.1f}%)")

        # 2. Web記事との比較（標準版）
        if check_web:
            web_similarity = self.similarity_checker.check_similarity_with_web(
                title=title,
                keywords=keywords,
                check_content=False
            )
            print(f"\n【Web記事との比較】")
            print(f"  {web_similarity['message']}")

            if web_similarity.get('web_similar_articles'):
                print(f"  類似度上位3件:")
                for sim_article in web_similarity['web_similar_articles'][:3]:
                    print(f"    - {sim_article['title']} ({sim_article['total_similarity']*100:.1f}%)")
                    print(f"      URL: {sim_article['url']}")

        # 警告がある場合は再生成を提案
        if own_similarity['warning']:
            print(f"\n⚠️  類似度が高いため、差別化を推奨します。")

            if 'differentiation_points' in own_similarity:
                print(f"\n【差別化ポイント】")
                for i, point in enumerate(own_similarity['differentiation_points'], 1):
                    print(f"  {i}. {point}")

            choice = input("\n差別化して再生成しますか？ (y/n): ").strip().lower()

            if choice == 'y':
                print("\n🔄 差別化して再生成中...\n")
                article = self.article_generator.regenerate_with_differentiation(
                    title=title,
                    keywords=keywords,
                    description=description,
                    differentiation_points=own_similarity.get('differentiation_points', []),
                    price=price
                )
                print(f"✅ 再生成完了 ({len(article['full_content'])}文字)\n")

        return article

    def save_article(self, article: dict):
        """記事を保存"""
        print(f"\n💾 記事を保存中...\n")

        # ファイルに保存
        filepath = self.formatter.save_to_file(article)
        print(f"✅ 記事ファイル: {filepath}")

        # メタデータファイルを生成
        self.formatter.generate_metadata_file(article, filepath)
        print(f"✅ メタデータ: {filepath.replace('.md', '_metadata.txt')}")

        # データベースに保存
        article_id = self.article_db.add_article(article)
        print(f"✅ データベースID: {article_id}\n")

        # プレビューを表示
        print("="*60)
        print("【記事プレビュー】")
        print("="*60)
        preview = self.formatter.create_preview(article, preview_length=200)
        print(preview)
        print("="*60)

        return filepath

    def interactive_mode(self):
        """対話モードでシステムを実行"""
        print("\n" + "="*60)
        print("  Note自動化システム - 対話モード")
        print("="*60 + "\n")

        while True:
            print("\n【メニュー】")
            print("1. トピック候補を生成")
            print("2. 記事を生成（トピックを手動入力）")
            print("3. 記事を生成（未使用トピックから選択）")
            print("4. 保存済み記事を表示")
            print("5. 終了")

            choice = input("\n選択してください (1-5): ").strip()

            if choice == "1":
                category = input("カテゴリを入力 (例: 副業・ビジネス, 健康, 人間関係) [汎用]: ").strip() or "汎用"
                count = input("生成するトピック数 [10]: ").strip() or "10"
                try:
                    count = int(count)
                    self.generate_topics(category, count)
                except ValueError:
                    print("❌ 無効な数値です。")

            elif choice == "2":
                title = input("\n記事タイトル: ").strip()
                if not title:
                    print("❌ タイトルを入力してください。")
                    continue

                keywords_str = input("キーワード（カンマ区切り）: ").strip()
                keywords = [k.strip() for k in keywords_str.split(',') if k.strip()]

                if not keywords:
                    print("❌ キーワードを入力してください。")
                    continue

                description = input("説明（オプション）: ").strip()
                price = input(f"価格 [{config.DEFAULT_PRICE}円]: ").strip() or str(config.DEFAULT_PRICE)

                try:
                    price = int(price)
                except ValueError:
                    price = config.DEFAULT_PRICE

                check_web = input("Web記事との類似性もチェックしますか？ (y/n) [n]: ").strip().lower() == 'y'

                article = self.generate_article_from_topic(
                    title=title,
                    keywords=keywords,
                    description=description,
                    price=price,
                    check_web=check_web
                )

                save = input("\n記事を保存しますか？ (y/n): ").strip().lower()
                if save == 'y':
                    self.save_article(article)

            elif choice == "3":
                unused_topics = self.topic_db.get_unused_topics(limit=10)

                if not unused_topics:
                    print("\n❌ 未使用のトピックがありません。先にトピックを生成してください。")
                    continue

                print("\n【未使用トピック】")
                for i, topic in enumerate(unused_topics, 1):
                    print(f"{i}. {topic['title']}")
                    print(f"   キーワード: {', '.join(topic['keywords'])}")

                topic_choice = input(f"\nトピックを選択 (1-{len(unused_topics)}): ").strip()

                try:
                    topic_idx = int(topic_choice) - 1
                    if 0 <= topic_idx < len(unused_topics):
                        selected_topic = unused_topics[topic_idx]

                        price = input(f"価格 [{config.DEFAULT_PRICE}円]: ").strip() or str(config.DEFAULT_PRICE)
                        price = int(price)

                        check_web = input("Web記事との類似性もチェックしますか？ (y/n) [n]: ").strip().lower() == 'y'

                        article = self.generate_article_from_topic(
                            title=selected_topic['title'],
                            keywords=selected_topic['keywords'],
                            description=selected_topic.get('description', ''),
                            price=price,
                            check_web=check_web
                        )

                        save = input("\n記事を保存しますか？ (y/n): ").strip().lower()
                        if save == 'y':
                            self.save_article(article)
                            # トピックを使用済みにマーク
                            self.topic_db.mark_as_used(selected_topic['title'])
                    else:
                        print("❌ 無効な選択です。")
                except ValueError:
                    print("❌ 無効な入力です。")

            elif choice == "4":
                articles = self.article_db.get_recent_articles(limit=10)

                if not articles:
                    print("\n保存済みの記事がありません。")
                    continue

                print(f"\n【最近の記事 ({len(articles)}件)】")
                for i, article in enumerate(articles, 1):
                    print(f"{i}. {article['title']}")
                    print(f"   作成日: {article.get('created_at', 'N/A')[:10]}")
                    print(f"   文字数: {len(article.get('full_content', ''))}文字")

            elif choice == "5":
                print("\n終了します。")
                break

            else:
                print("❌ 無効な選択です。")


def main():
    """メイン関数"""
    # APIキーの確認
    if not config.ANTHROPIC_API_KEY:
        print("❌ エラー: ANTHROPIC_API_KEYが設定されていません。")
        print("   .envファイルにAPIキーを設定してください。")
        sys.exit(1)

    automation = NoteAutomation()

    # コマンドライン引数がある場合
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "topics":
            category = sys.argv[2] if len(sys.argv) > 2 else "汎用"
            count = int(sys.argv[3]) if len(sys.argv) > 3 else 10
            automation.generate_topics(category, count)

        elif command == "article":
            if len(sys.argv) < 4:
                print("使い方: python main.py article <タイトル> <キーワード1,キーワード2,...>")
                sys.exit(1)

            title = sys.argv[2]
            keywords = sys.argv[3].split(',')
            description = sys.argv[4] if len(sys.argv) > 4 else ""

            article = automation.generate_article_from_topic(
                title=title,
                keywords=keywords,
                description=description
            )
            automation.save_article(article)

        else:
            print(f"❌ 不明なコマンド: {command}")
            print("\n使い方:")
            print("  python main.py              # 対話モード")
            print("  python main.py topics [カテゴリ] [件数]")
            print("  python main.py article <タイトル> <キーワード> [説明]")
            sys.exit(1)
    else:
        # 対話モード
        automation.interactive_mode()


if __name__ == "__main__":
    main()
