import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AppConfig:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    serpapi_api_key: str = os.getenv("SERPAPI_API_KEY", "")
    ncbi_api_key: str = os.getenv("NCBI_API_KEY", "")
    ncbi_email: str = os.getenv("NCBI_EMAIL", "")
    semantic_scholar_api_key: str = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "30"))


DEFAULT_THEME_CSS = """
<style>
:root {
  --bg: #0f172a;
  --card: #111827;
  --text: #e5e7eb;
  --accent: #38bdf8;
}
.stApp { background: var(--bg); color: var(--text); }
div[data-testid="stSidebar"] { background: #020617; }
section.main > div { padding-top: 1rem; }
.block-container { max-width: 1200px; }
</style>
"""
