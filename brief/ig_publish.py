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
FB_API = "https://graph.facebook.com"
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


def _is_facebook_token(token: str) -> bool:
    """Unified Login / Facebook Login anahtarları "EA" ile başlar ve graph.facebook.com kullanır."""
    return token.startswith("EA")


def _resolve_target(client: httpx.Client, token: str) -> tuple[str, str]:
    """(api kökü, hesap yolu) döndürür. Instagram anahtarında "me", Facebook anahtarında IG kullanıcı id'si."""
    if not _is_facebook_token(token):
        return API, "me"
    ig_id = os.getenv("INSTAGRAM_USER_ID", "").strip()
    errors: list[str] = []

    def note(path: str, r: httpx.Response) -> None:
        if r.status_code >= 400:
            errors.append(f"{path} → {r.status_code}: {r.text[:200]}")
        elif not r.json().get("data"):
            errors.append(f"{path} → boş liste")

    if not ig_id:
        # Unified Login: sistem kullanıcısı anahtarı, paylaşılan IG hesapları burada listelenir
        r = client.get(f"{FB_API}/{VERSION}/me/assigned_instagram_accounts",
                       params={"fields": "id,username", "access_token": token})
        note("me/assigned_instagram_accounts", r)
        if r.status_code < 400 and r.json().get("data"):
            ig_id = r.json()["data"][0]["id"]
    if not ig_id:
        for path in ("me/accounts", "me/assigned_pages"):
            r = client.get(f"{FB_API}/{VERSION}/{path}",
                           params={"fields": "instagram_business_account", "access_token": token})
            note(path, r)
            if r.status_code < 400:
                for page in r.json().get("data", []):
                    if page.get("instagram_business_account"):
                        ig_id = page["instagram_business_account"]["id"]
                        break
            if ig_id:
                break
    if not ig_id:
        raise RuntimeError("Facebook anahtarı için Instagram hesabı bulunamadı; INSTAGRAM_USER_ID tanımlayın. "
                           "Meta yanıtları: " + " | ".join(errors))
    log.info("Instagram hesap id: %s", ig_id)
    return FB_API, ig_id


def _maybe_refresh(client: httpx.Client) -> str:
    """Anahtar 7 günden eskiyse yenile (Instagram anahtarları 60 gün geçerli)."""
    token = _current_token()
    if _is_facebook_token(token):
        return token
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


def _post(client: httpx.Client, path: str, token: str, api: str = API, **data) -> dict:
    r = client.post(f"{api}/{VERSION}/{path}", data={**data, "access_token": token})
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram API hatası {r.status_code}: {r.text[:300]}")
    return r.json()


ITEM_RETRIES = 3
ITEM_RETRY_DELAY = 30


def _post_retry(client: httpx.Client, path: str, token: str, api: str = API, **data) -> dict:
    """Görsel öğesi oluştururken Meta bazen görseli indirirken zaman aşımına düşüyor
    (ör. hata 2207003 "Medyanın indirilmesi çok uzun sürüyor"). Birkaç kez yeniden dener."""
    for attempt in range(ITEM_RETRIES):
        try:
            return _post(client, path, token, api, **data)
        except (RuntimeError, httpx.HTTPError) as e:
            if attempt == ITEM_RETRIES - 1:
                raise
            log.warning("Instagram öğesi oluşturulamadı (deneme %d/%d): %s", attempt + 1, ITEM_RETRIES, e)
            time.sleep(ITEM_RETRY_DELAY)
    raise AssertionError("unreachable")


def _wait_ready(client: httpx.Client, container_id: str, token: str, tries: int = 10, delay: int = 30,
                api: str = API) -> None:
    for _ in range(tries):
        r = client.get(f"{api}/{VERSION}/{container_id}", params={"fields": "status_code", "access_token": token})
        status = r.json().get("status_code")
        if status == "FINISHED":
            return
        if status in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram kapsayıcısı başarısız: {status}")
        time.sleep(delay)
    raise RuntimeError("Instagram kapsayıcısı zamanında hazır olmadı")


def _marker(date: str) -> Path:
    return settings.data_dir / "instagram_published" / f"{date}.json"


def is_published(date: str) -> bool:
    return _marker(date).exists()


def publish(ed: Edition, image_count: int, caption: str) -> str:
    """Carousel'i paylaşır, paylaşılan gönderinin id'sini döndürür."""
    marker = _marker(ed.date)
    if marker.exists():
        log.info("Instagram: %s zaten paylaşılmış, atlanıyor", ed.date)
        return json.loads(marker.read_text())["media_id"]
    base = f"{settings.site_url}/instagram/{ed.date}"
    with httpx.Client(timeout=60) as client:
        token = _maybe_refresh(client)
        api, who = _resolve_target(client, token)
        children = []
        for i in range(1, min(image_count, 10) + 1):
            res = _post_retry(client, f"{who}/media", token, api, image_url=f"{base}/{i:02d}.jpg", is_carousel_item="true")
            children.append(res["id"])
        for cid in children:
            _wait_ready(client, cid, token, tries=6, delay=10, api=api)
        carousel = _post(client, f"{who}/media", token, api, media_type="CAROUSEL", children=",".join(children), caption=caption)
        _wait_ready(client, carousel["id"], token, api=api)
        res = _post(client, f"{who}/media_publish", token, api, creation_id=carousel["id"])
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps({"media_id": res["id"], "at": datetime.now(timezone.utc).isoformat()}))
    log.info("Instagram: sayı #%d paylaşıldı (%s)", ed.number, res["id"])
    return res["id"]
