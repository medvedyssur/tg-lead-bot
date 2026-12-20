from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = PROJECT_ROOT / ".env"
if _ENV_PATH.exists():
    load_dotenv(_ENV_PATH, override=False)


@dataclass(frozen=True)
class Settings:
    bot_token: str
    manager_chat_id: int | None
    db_path: Path
    kb_path: Path
    webhook_url: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str


def load_settings() -> Settings:
    raw_chat = os.getenv("MANAGER_CHAT_ID", "").strip()
    manager_chat_id: int | None = None
    if raw_chat:
        try:
            manager_chat_id = int(raw_chat)
        except ValueError:
            manager_chat_id = None

    return Settings(
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
        manager_chat_id=manager_chat_id,
        db_path=Path(os.getenv("DB_PATH", str(PROJECT_ROOT / "data" / "leads.sqlite3"))),
        kb_path=Path(os.getenv("KB_PATH", str(PROJECT_ROOT / "data" / "kb.json"))),
        webhook_url=os.getenv("WEBHOOK_URL", "").strip(),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_base_url=(
            os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1/chat/completions").strip()
            or "https://api.groq.com/openai/v1/chat/completions"
        ),
        llm_model=os.getenv("LLM_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b",
    )
