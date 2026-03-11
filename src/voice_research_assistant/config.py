import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ── Required ──────────────────────────────────────────────────────────────────
OPENAI_API_KEY: str = os.environ["OPENAI_API_KEY"]

# ── Session / Memory ──────────────────────────────────────────────────────────
SESSION_ID: str = os.getenv("SESSION_ID", "default-user")
DB_PATH: str = os.getenv("DB_PATH", "data/conversations.db")

# ── Models ────────────────────────────────────────────────────────────────────
GENERAL_MODEL: str = os.getenv("GENERAL_MODEL", "gpt-4o-mini")
SPECIALIST_MODEL: str = os.getenv("SPECIALIST_MODEL", "gpt-4o")

# ── Audio ─────────────────────────────────────────────────────────────────────
SAMPLE_RATE: int = 24_000   # Hz — required by OpenAI TTS/STT
CHANNELS: int = 1           # mono
DTYPE: str = "int16"

# ── TTS ───────────────────────────────────────────────────────────────────────
TTS_VOICE: str = "nova"

# ── Ensure DB directory exists ────────────────────────────────────────────────
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
