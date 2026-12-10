from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    # Sağlayıcı sırası: ilki başarısız olursa sıradakine geçilir
    llm_providers: tuple[str, ...] = tuple(
        p.strip() for p in os.getenv("LLM_PROVIDERS", "gemini,claude").split(",") if p.strip()
    )
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_writer_model: str = os.getenv("GEMINI_WRITER_MODEL", "gemini-3.8-flash")
    gemini_selector_model: str = os.getenv("GEMINI_SELECTOR_MODEL", "gemini-3.8-flash")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    writer_model: str = os.getenv("BRIEF_WRITER_MODEL", "claude-haiku-5-5")
    selector_model: str = os.getenv("BRIEF_SELECTOR_MODEL", "claude-haiku-5-5")
    site_url: str = os.getenv("BRIEF_SITE_URL", "https://brief.yalpyy.dev").rstrip("/")
    timezone: str = os.getenv("BRIEF_TIMEZONE", "Europe/Istanbul")
    run_at: str = os.getenv("BRIEF_RUN_AT", "06:15")
    top_count: int = int(os.getenv("BRIEF_TOP_COUNT", "6"))
    brief_count: int = int(os.getenv("BRIEF_BRIEF_COUNT", "4"))
    instagram: str = os.getenv("BRIEF_INSTAGRAM", "brief.bulten")
    data_dir: Path = Path(os.getenv("BRIEF_DATA_DIR", str(ROOT / "data")))
    public_dir: Path = Path(os.getenv("BRIEF_PUBLIC_DIR", str(ROOT / "public")))
    email_enabled: bool = _bool("EMAIL_ENABLED", False)
    email_provider: str = os.getenv("EMAIL_PROVIDER", "smtp")
    email_from: str = os.getenv("EMAIL_FROM", "brief. <bulten@yalpyy.dev>")
    smtp_host: str = os.getenv("SMTP_HOST", "")
    smtp_port: int = int(os.getenv("SMTP_PORT", "587"))
    smtp_user: str = os.getenv("SMTP_USER", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    resend_api_key: str = os.getenv("RESEND_API_KEY", "")

    @property
    def editions_dir(self) -> Path:
        return self.data_dir / "editions"


settings = Settings()
