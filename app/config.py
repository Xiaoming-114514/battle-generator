"""配置加载模块。从 .env 文件读取用户自定义的 API Key 与运行参数。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录 (battle-generator/)
ROOT_DIR = Path(__file__).resolve().parent.parent

load_dotenv(ROOT_DIR / ".env")

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
PORT = int(os.getenv("PORT", "8000"))
SESSION_DIR = Path(os.getenv("SESSION_DIR", ROOT_DIR / "sessions"))

DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
TAVILY_BASE_URL = "https://api.tavily.com/search"
