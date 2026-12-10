"""Kaynak sayfayı indirip ana metni çıkarır."""
from __future__ import annotations

import logging

import httpx
import trafilatura

log = logging.getLogger(__name__)

UA = "Mozilla/5.0 (compatible; brief-newsletter/1.0; +https://brief.yalpyy.dev)"
MAX_CHARS = 20_000


def read_article(url: str, client: httpx.Client | None = None) -> str | None:
    """Ana metni döndürür; okunamazsa (paywall, bot engeli, çok kısa) None."""
    own = client is None
    client = client or httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": UA})
    try:
        resp = client.get(url)
        if resp.status_code >= 400 or "html" not in resp.headers.get("content-type", "html"):
            return None
        text = trafilatura.extract(resp.text, url=url, include_comments=False, include_tables=False)
    except Exception as e:  # noqa: BLE001
        log.info("Okunamadı %s: %s", url, e)
        return None
    finally:
        if own:
            client.close()
    if not text or len(text) < 400:
        return None
    return text[:MAX_CHARS]
