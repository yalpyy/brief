"""Haber adaylarını toplar: Hacker News API + RSS kaynakları."""
from __future__ import annotations

import logging
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import feedparser
import httpx

from .config import ROOT
from .models import Candidate

log = logging.getLogger(__name__)

HN_API = "https://hacker-news.firebaseio.com/v0"
UA = "brief-newsletter/1.0 (+https://brief.yalpyy.dev)"


def domain_of(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def load_source_config(path=None) -> dict:
    with open(path or ROOT / "sources.toml", "rb") as f:
        return tomllib.load(f)


def fetch_hn(client: httpx.Client, min_score: int, max_items: int, since: datetime) -> list[Candidate]:
    ids = client.get(f"{HN_API}/topstories.json").json()[:max_items]

    def item(i: int):
        try:
            return client.get(f"{HN_API}/item/{i}.json").json()
        except Exception as e:  # noqa: BLE001
            log.warning("HN item %s alınamadı: %s", i, e)
            return None

    with ThreadPoolExecutor(max_workers=16) as pool:
        items = list(pool.map(item, ids))

    out = []
    for it in items:
        if not it or it.get("type") != "story" or it.get("dead") or it.get("deleted"):
            continue
        if not it.get("url") or it.get("score", 0) < min_score:
            continue
        if datetime.fromtimestamp(it["time"], timezone.utc) < since:
            continue
        out.append(
            Candidate(
                id=f"hn-{it['id']}",
                title=it["title"],
                url=it["url"],
                domain=domain_of(it["url"]),
                origin="hn",
                score=it.get("score", 0),
                comments=it.get("descendants", 0),
                hn_url=f"https://news.ycombinator.com/item?id={it['id']}",
                published=datetime.fromtimestamp(it["time"], timezone.utc).isoformat(),
            )
        )
    return out


def fetch_rss(client: httpx.Client, feed: dict, since: datetime) -> list[Candidate]:
    try:
        resp = client.get(feed["url"])
        resp.raise_for_status()
    except Exception as e:  # noqa: BLE001
        log.warning("RSS alınamadı (%s): %s", feed["name"], e)
        return []
    parsed = feedparser.parse(resp.content)
    out = []
    for n, entry in enumerate(parsed.entries[:30]):
        link = entry.get("link")
        if not link:
            continue
        ts = entry.get("published_parsed") or entry.get("updated_parsed")
        when = datetime.fromtimestamp(time.mktime(ts), timezone.utc) if ts else None
        if when and when < since:
            continue
        out.append(
            Candidate(
                id=f"rss-{feed['name'].lower().replace(' ', '-')}-{n}",
                title=entry.get("title", "").strip(),
                url=link,
                domain=domain_of(link),
                origin=feed["name"],
                score=int(feed.get("weight", 1)) * 100,
                published=when.isoformat() if when else None,
            )
        )
    return out


def collect(hours: int = 26, config: dict | None = None) -> list[Candidate]:
    cfg = config or load_source_config()
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    candidates: list[Candidate] = []
    with httpx.Client(timeout=20, follow_redirects=True, headers={"User-Agent": UA}) as client:
        hn = cfg.get("hackernews", {})
        if hn.get("enabled", True):
            try:
                candidates += fetch_hn(client, hn.get("min_score", 60), hn.get("max_items", 80), since)
            except Exception as e:  # noqa: BLE001
                log.error("Hacker News alınamadı: %s", e)
        for feed in cfg.get("rss", []):
            candidates += fetch_rss(client, feed, since)
    return dedupe(candidates)


def _norm(url: str) -> str:
    p = urlparse(url)
    return (domain_of(url) + p.path).rstrip("/").lower()


def dedupe(cands: list[Candidate]) -> list[Candidate]:
    """Aynı URL birden fazla kaynakta varsa HN olanı (tartışma linki için) tutar."""
    seen: dict[str, Candidate] = {}
    for c in cands:
        key = _norm(c.url)
        prev = seen.get(key)
        if prev is None or (c.origin == "hn" and prev.origin != "hn"):
            seen[key] = c
    return list(seen.values())
