"""
Note自動化システムの設定ファイル
"""
import os
from dotenv import load_dotenv

# 環境変数の読み込み
load_dotenv()

# API Keys
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GOOGLE_CSE_ID = os.getenv("GOOGLE_CSE_ID")

# 記事生成設定
DEFAULT_PRICE = int(os.getenv("DEFAULT_PRICE", "300"))  # 有料記事の価格（円）
SIMILARITY_THRESHOLD = int(os.getenv("SIMILARITY_THRESHOLD", "70"))  # 類似度の警告閾値（%）

# Claude設定
CLAUDE_MODEL = "claude-3-5-sonnet-20241022"  # 最新のSonnet 3.5
CLAUDE_MAX_TOKENS = 4096

# ファイルパス
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
ARTICLES_DB = os.path.join(DATA_DIR, "articles.json")
TOPICS_DB = os.path.join(DATA_DIR, "topics.json")

# Google検索設定
GOOGLE_SEARCH_RESULTS = 10  # 取得する検索結果の数

# 記事構成設定
FREE_CONTENT_RATIO = 0.4  # 無料部分の割合（全体の40%を無料に）
