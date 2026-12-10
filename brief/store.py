from __future__ import annotations

from .config import settings
from .models import Edition


def path_for(date: str):
    return settings.editions_dir / f"{date}.json"


def save(ed: Edition) -> None:
    settings.editions_dir.mkdir(parents=True, exist_ok=True)
    path_for(ed.date).write_text(ed.model_dump_json(indent=2), encoding="utf-8")


def load_all() -> list[Edition]:
    if not settings.editions_dir.exists():
        return []
    eds = [Edition.model_validate_json(p.read_text(encoding="utf-8")) for p in settings.editions_dir.glob("*.json")]
    return sorted(eds, key=lambda e: e.date, reverse=True)


def next_number(date: str) -> int:
    eds = load_all()
    for e in eds:
        if e.date == date:
            return e.number
    return max((e.number for e in eds), default=0) + 1
