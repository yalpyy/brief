"""Instagram'a carousel paylaşımı (resmî Instagram API, Instagram Login).

Gerekenler (Coolify ortam değişkenleri):
  INSTAGRAM_ACCESS_TOKEN   Meta uygulama panelinden üretilen uzun ömürlü anahtar
  INSTAGRAM_AUTO_PUBLISH   true ise her sabah otomatik paylaşır (varsayılan: true)

Akış: her görsel için carousel öğesi → carousel kapsayıcısı → hazır olunca yayınla.
Görseller sitenin /instagram/<tarih>/NN.jpg adresinden herkese açık olarak okunur.
Anahtar 60 gün geçerli; 7 günden eski olduğunda otomatik yenilenir ve data/ altına kaydedilir.
"""
from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from .config import settings
from .models import Edition

log = logging.getLogger(__name__)

API = "https://graph.instagram.com"
VERSION = os.getenv("INSTAGRAM_API_VERSION", "v25.0")
REFRESH_AFTER_DAYS = 7


def _token_file() -> Path:
    return settings.data_dir / "instagram_token.json"


def enabled() -> bool:
    return bool(_current_token()) and os.getenv("INSTAGRAM_AUTO_PUBLISH", "true").lower() in {"1", "true", "yes", "on"}


def _current_token() -> str:
    f = _token_file()
    if f.exists():
        try:
            return json.loads(f.read_text())["access_token"]
        except Exception:  # noqa: BLE001
            pass
    return os.getenv("INSTAGRAM_ACCESS_TOKEN", "")


def _maybe_refresh(client: httpx.Client) -> str:
    """Anahtar 7 günden eskiyse yenile (Instagram anahtarları 60 gün geçerli)."""
    token = _current_token()
    f = _token_file()
    saved_at = None
    if f.exists():
        try:
            saved_at = datetime.fromisoformat(json.loads(f.read_text())["saved_at"])
        except Exception:  # noqa: BLE001
            saved_at = None
    if saved_at and (datetime.now(timezone.utc) - saved_at).days < REFRESH_AFTER_DAYS:
        return token
    try:
        r = client.get(f"{API}/refresh_access_token", params={"grant_type": "ig_refresh_token", "access_token": token})
        r.raise_for_status()
        token = r.json()["access_token"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"access_token": token, "saved_at": datetime.now(timezone.utc).isoformat()}))
        log.info("Instagram anahtarı yenilendi")
    except Exception as e:  # noqa: BLE001
        log.warning("Instagram anahtarı yenilenemedi (mevcut anahtarla devam): %s", e)
    return token


def _post(client: httpx.Client, path: str, token: str, **data) -> dict:
    r = client.post(f"{API}/{VERSION}/{path}", data={**data, "access_token": token})
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram API hatası {r.status_code}: {r.text[:300]}")
    return r.json()


def _wait_ready(client: httpx.Client, container_id: str, token: str, tries: int = 10, delay: int = 30) -> None:
    for _ in range(tries):
        r = client.get(f"{API}/{VERSION}/{container_id}", params={"fields": "status_code", "access_token": token})
        status = r.json().get("status_code")
        if status == "FINISHED":
            return
        if status in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram kapsayıcısı başarısız: {status}")
        time.sleep(delay)
    raise RuntimeError("Instagram kapsayıcısı zamanında hazır olmadı")


def publish(ed: Edition, image_count: int, caption: str) -> str:
    """Carousel'i paylaşır, paylaşılan gönderinin id'sini döndürür."""
    marker = settings.data_dir / "instagram_published" / f"{ed.date}.json"
    if marker.exists():
        log.info("Instagram: %s zaten paylaşılmış, atlanıyor", ed.date)
        return json.loads(marker.read_text())["media_id"]
    base = f"{settings.site_url}/instagram/{ed.date}"
    with httpx.Client(timeout=60) as client:
        token = _maybe_refresh(client)
        children = []
        for i in range(1, min(image_count, 10) + 1):
            res = _post(client, "me/media", token, image_url=f"{base}/{i:02d}.jpg", is_carousel_item="true")
            children.append(res["id"])
        for cid in children:
            _wait_ready(client, cid, token, tries=6, delay=10)
        carousel = _post(client, "me/media", token, media_type="CAROUSEL", children=",".join(children), caption=caption)
        _wait_ready(client, carousel["id"], token)
        res = _post(client, "me/media_publish", token, creation_id=carousel["id"])
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({"media_id": res["id"], "at": datetime.now(timezone.utc).isoformat()}))
    log.info("Instagram: sayı #%d paylaşıldı (%s)", ed.number, res["id"])
    return res["id"]
