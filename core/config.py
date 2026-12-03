
import os
from dataclasses import dataclass

from dotenv import load_dotenv


# Load local .env values without overwriting existing system variables.
load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_name: str
    log_level: str
    ai_provider: str
    gemini_api_key: str
    openai_api_key: str
    gemini_model: str


def get_settings() -> Settings:
    """Load and validate application settings."""

    app_name = os.getenv("JARVIS_APP_NAME", "JARVIS AI").strip()
    log_level = os.getenv("JARVIS_LOG_LEVEL", "INFO").strip().upper()
    ai_provider = os.getenv("AI_PROVIDER", "gemini").strip().lower()
    gemini_model = os.getenv(
        "GEMINI_MODEL", "gemini-3.8-flash"
    ).strip()

    allowed_log_levels = {
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    }

    if not app_name:
        app_name = "JARVIS AI"

    if log_level not in allowed_log_levels:
        log_level = "INFO"

    if ai_provider not in {"gemini", "openai"}:
        raise ValueError(
            "AI_PROVIDER must be either 'gemini' or 'openai'."
        )

    return Settings(
        app_name=app_name,
        log_level=log_level,
        ai_provider=ai_provider,
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        gemini_model=gemini_model or "gemini-3.8-flash",
    )
