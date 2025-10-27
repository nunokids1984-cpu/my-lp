"""
トピック収集モジュール
"""
import anthropic
from typing import List, Dict
import config


class TopicCollector:
    """トピック候補を収集するクラス"""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

    def generate_topics(self, category: str = "汎用", count: int = 10) -> List[Dict]:
        """
        Claudeを使ってトピック候補を生成

        Args:
            category: カテゴリ（例: "副業", "健康", "人間関係", "汎用"）
            count: 生成するトピック数

        Returns:
            トピックのリスト
        """
        prompt = self._build_topic_prompt(category, count)

        message = self.client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=2048,
            temperature=1.0,  # 創造性を高める
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # レスポンスをパース
        response_text = message.content[0].text
        topics = self._parse_topics(response_text)

        return topics

    def _build_topic_prompt(self, category: str, count: int) -> str:
        """トピック生成用のプロンプトを構築"""
        return f"""あなたはnote記事のネタ探しを手伝うアシスタントです。

以下の条件でnote記事のトピック候補を{count}個提案してください：

【条件】
- カテゴリ: {category}
- 人々が実際に悩んでいる、情報を求めているテーマ
- note読者（20-40代中心）の関心が高そうなもの
- 有料記事（300-500円）として販売可能な深い内容が書けるもの
- 検索されやすいキーワードを含む
- 競合が多すぎず、少なすぎないニッチなもの

【出力形式】
以下の形式で出力してください（必ず番号付きリストで）:

1. [タイトル] | [想定キーワード] | [簡単な説明]
2. [タイトル] | [想定キーワード] | [簡単な説明]
...

例:
1. 副業で月5万円稼ぐ具体的な3つの方法 | 副業,在宅ワーク,初心者 | 忙しい会社員でも無理なく始められる副業を具体的に解説
2. 朝活で人生が変わった私の3ヶ月レポート | 朝活,習慣化,生産性向上 | 朝活を成功させる具体的なステップと実体験を共有

それでは{count}個のトピックを提案してください。"""

    def _parse_topics(self, response_text: str) -> List[Dict]:
        """
        Claudeのレスポンスをパースしてトピックリストに変換

        レスポンス形式: "1. タイトル | キーワード | 説明"
        """
        topics = []
        lines = response_text.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line or not any(line.startswith(f"{i}.") for i in range(1, 100)):
                continue

            # "1. " のような番号を削除
            line = line.split('.', 1)[1].strip()

            # "|" で分割
            parts = [p.strip() for p in line.split('|')]

            if len(parts) >= 3:
                title = parts[0]
                keywords = [k.strip() for k in parts[1].split(',')]
                description = parts[2]

                topics.append({
                    "title": title,
                    "keywords": keywords,
                    "description": description,
                    "category": ""
                })

        return topics

    def search_trending_topics(self) -> List[Dict]:
        """
        トレンドトピックを検索（将来的な拡張用）
        現在はClaudeに最新トレンドを考慮したトピックを提案させる
        """
        prompt = """あなたはnote記事のネタ探しを手伝うアシスタントです。

2024-2025年に人々が特に関心を持っているトレンドトピックを10個提案してください。

【条件】
- 時事的で旬なテーマ
- note読者の関心が高そうなもの
- AI、リモートワーク、副業、ウェルネスなど現代的なテーマ
- 有料記事として販売可能な深い内容が書けるもの

【出力形式】
以下の形式で出力してください（必ず番号付きリストで）:

1. [タイトル] | [想定キーワード] | [簡単な説明]
2. [タイトル] | [想定キーワード] | [簡単な説明]
...

それでは10個のトレンドトピックを提案してください。"""

        message = self.client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=2048,
            temperature=1.0,
            messages=[{"role": "user", "content": prompt}]
        )

        response_text = message.content[0].text
        return self._parse_topics(response_text)


if __name__ == "__main__":
    # テスト実行
    collector = TopicCollector()

    print("=== トピック候補を生成中 ===\n")
    topics = collector.generate_topics(category="副業・ビジネス", count=5)

    for i, topic in enumerate(topics, 1):
        print(f"{i}. {topic['title']}")
        print(f"   キーワード: {', '.join(topic['keywords'])}")
        print(f"   説明: {topic['description']}\n")
