"""
記事フォーマット出力モジュール
"""
import os
from datetime import datetime
from typing import Dict
import config


class NoteFormatter:
    """note投稿用にフォーマットするクラス"""

    def format_for_note(self, article: Dict) -> str:
        """
        記事をnote投稿用のMarkdown形式にフォーマット

        Args:
            article: 記事データ

        Returns:
            note投稿用のMarkdownテキスト
        """
        output = []

        # タイトル
        output.append(f"# {article['title']}\n")

        # 無料部分
        output.append(article['free_content'])
        output.append("\n")

        # 有料部分の区切り
        output.append("---\n")
        output.append(f"**ここから先は有料部分です（{article['price']}円）**\n")
        output.append("---\n\n")

        # 有料部分
        output.append(article['paid_content'])

        return "\n".join(output)

    def save_to_file(self, article: Dict, filename: str = None) -> str:
        """
        記事をファイルに保存

        Args:
            article: 記事データ
            filename: ファイル名（指定しない場合は自動生成）

        Returns:
            保存したファイルパス
        """
        if filename is None:
            # ファイル名を自動生成
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_title = "".join(
                c for c in article['title'][:30]
                if c.isalnum() or c in (' ', '-', '_')
            ).strip().replace(' ', '_')
            filename = f"{timestamp}_{safe_title}.md"

        filepath = os.path.join(config.OUTPUT_DIR, filename)

        # ディレクトリが存在しない場合は作成
        os.makedirs(os.path.dirname(filepath), exist_ok=True)

        # フォーマットして保存
        formatted_content = self.format_for_note(article)

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(formatted_content)

        return filepath

    def generate_metadata_file(self, article: Dict, filepath: str):
        """
        記事のメタデータファイルを生成

        Args:
            article: 記事データ
            filepath: 記事ファイルのパス
        """
        metadata_path = filepath.replace('.md', '_metadata.txt')

        metadata_lines = [
            f"タイトル: {article['title']}",
            f"キーワード: {', '.join(article['keywords'])}",
            f"価格: {article['price']}円",
            f"文字数: {len(article['full_content'])}文字",
            f"  - 無料部分: {len(article['free_content'])}文字",
            f"  - 有料部分: {len(article['paid_content'])}文字",
            f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "要約:",
            article['summary'],
        ]

        with open(metadata_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(metadata_lines))

    def create_preview(self, article: Dict, preview_length: int = 300) -> str:
        """
        記事のプレビュー（冒頭部分）を生成

        Args:
            article: 記事データ
            preview_length: プレビューの文字数

        Returns:
            プレビューテキスト
        """
        free_content = article['free_content']

        if len(free_content) <= preview_length:
            preview = free_content
        else:
            preview = free_content[:preview_length] + "..."

        return f"""
【記事プレビュー】
タイトル: {article['title']}
キーワード: {', '.join(article['keywords'])}

{preview}

（続きは本文をご覧ください）
"""


if __name__ == "__main__":
    # テスト実行
    formatter = NoteFormatter()

    test_article = {
        "title": "テスト記事",
        "keywords": ["テスト", "サンプル"],
        "summary": "これはテスト記事です。",
        "free_content": "これは無料部分です。\n\nいくつかの段落があります。",
        "paid_content": "これは有料部分です。\n\n詳細な情報を提供します。",
        "full_content": "完全な記事内容",
        "price": 300
    }

    formatted = formatter.format_for_note(test_article)
    print("=== フォーマット結果 ===")
    print(formatted)
