from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Candidate(BaseModel):
    """Bir haber adayı (HN veya RSS'ten)."""

    id: str
    title: str
    url: str
    domain: str
    origin: str  # "hn" ya da RSS kaynak adı
    score: int = 0
    comments: int = 0
    hn_url: str | None = None
    published: str | None = None


Tag = Literal["AI", "Güvenlik", "Yazılım", "Donanım", "İş Dünyası", "Politika", "Bilim", "Altyapı"]


class Story(BaseModel):
    kind: Literal["top", "brief"]
    url: str
    domain: str
    hn_url: str | None = None
    tag: str
    title_tr: str
    title_en: str
    short_tr: str  # kapak/listeler için kısa başlık
    short_en: str
    summary_tr: str
    summary_en: str
    why_tr: str | None = None
    why_en: str | None = None

    def __getitem__(self, key: str):
        """Şablonlarda s["title_" ~ lang] gibi dile göre alan erişimi için."""
        return getattr(self, key)


class Link(BaseModel):
    title: str
    url: str
    domain: str
    hn_url: str | None = None


class Edition(BaseModel):
    number: int
    date: str  # YYYY-MM-DD
    stories: list[Story]
    also: list[Link] = Field(default_factory=list)
    writer_model: str = ""  # bilgi amaçlı

    @property
    def top(self) -> list[Story]:
        return [s for s in self.stories if s.kind == "top"]

    @property
    def briefs(self) -> list[Story]:
        return [s for s in self.stories if s.kind == "brief"]
