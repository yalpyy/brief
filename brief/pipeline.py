"""Günlük sayıyı uçtan uca üretir: topla → seç → oku → yaz → kaydet."""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx

from . import llm, reader, sources, store
from .config import settings
from .models import Candidate, Edition, Link, Story

log = logging.getLogger(__name__)
ALSO_COUNT = 3


def today() -> str:
    return datetime.now(ZoneInfo(settings.timezone)).date().isoformat()


def build_edition(date: str | None = None, candidates: list[Candidate] | None = None) -> Edition:
    date = date or today()
    want = settings.top_count + settings.brief_count
    cands = candidates if candidates is not None else sources.collect()
    log.info("%d aday toplandı", len(cands))
    if not cands:
        raise RuntimeError("Hiç haber adayı bulunamadı")
    by_id = {c.id: c for c in cands}
    ranked = [by_id[i] for i in llm.select(cands, want)]

    # Sayfaları paralel oku
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": reader.UA}) as client:
        with ThreadPoolExecutor(max_workers=8) as pool:
            texts = list(pool.map(lambda c: reader.read_article(c.url, client), ranked))

    readable: list[tuple[Candidate, str]] = []
    also: list[Link] = []
    for c, text in zip(ranked, texts):
        if text and len(readable) < want:
            readable.append((c, text))
        elif not text and len(also) < ALSO_COUNT:
            # Ahead'deki gibi: öne çıktı ama sayfası okunamadı
            also.append(Link(title=c.title, url=c.url, domain=c.domain, hn_url=c.hn_url))

    def write(i_ct):
        i, (c, text) = i_ct
        kind = "top" if i < settings.top_count else "brief"
        try:
            draft = llm.write_story(c, text, kind)
        except Exception as e:  # noqa: BLE001
            log.error("Özet yazılamadı (%s): %s", c.url, e)
            return None
        if draft is None:
            return None
        return Story(kind=kind, url=c.url, domain=c.domain, hn_url=c.hn_url, **draft.model_dump())

    with ThreadPoolExecutor(max_workers=4) as pool:
        stories = [s for s in pool.map(write, enumerate(readable)) if s]

    if not stories:
        # Boş sayı yayınlama: önceki sayılar sitede kalsın, zamanlayıcı yeniden denesin
        raise RuntimeError("Hiç haber yazılamadı (LLM sağlayıcılarını ve API anahtarlarını kontrol et)")

    # Bir ana haber düştüyse kısa haberlerden terfi ettir
    tops = [s for s in stories if s.kind == "top"]
    briefs = [s for s in stories if s.kind == "brief"]
    while len(tops) < settings.top_count and briefs:
        tops.append(briefs.pop(0).model_copy(update={"kind": "top"}))
    ed = Edition(
        number=store.next_number(date),
        date=date,
        stories=tops + briefs,
        also=also,
        writer_model=",".join(settings.llm_providers),
    )
    store.save(ed)
    log.info("Sayı #%d (%s) kaydedildi: %d haber", ed.number, date, len(ed.stories))
    return ed
