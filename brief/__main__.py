"""Komut satırı:

  python -m brief run         # sayıyı üret + siteyi kur + Instagram görselleri (+ e-posta açıksa gönder)
  python -m brief build       # sadece siteyi yeniden üret
  python -m brief instagram [YYYY-MM-DD]          # görselleri yeniden üret
  python -m brief instagram-publish [YYYY-MM-DD]  # Instagram'a paylaş
  python -m brief sample      # API anahtarı olmadan örnek sayı ile siteyi dene
  python -m brief schedule    # her gün BRIEF_RUN_AT saatinde run (Docker'da varsayılan)
"""
from __future__ import annotations

import logging
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import site, store
from .config import settings

log = logging.getLogger("brief")


def cmd_run(date: str | None = None) -> None:
    from . import instagram, mailer, pipeline

    ed = pipeline.build_edition(date)
    try:
        instagram.render(ed)
    except Exception as e:  # noqa: BLE001
        log.error("Instagram görselleri üretilemedi: %s", e)
    site.build()
    _publish_instagram(ed)
    mailer.send_edition(ed, html="", text="", recipients=[], subject=f"brief. #{ed.number}")
    log.info("Tamam: %s/sayi/%s/", settings.site_url, ed.date)


def _publish_instagram(ed) -> None:
    from . import ig_publish, instagram

    if not ig_publish.enabled():
        log.info("Instagram otomatik paylaşım kapalı (INSTAGRAM_ACCESS_TOKEN yok)")
        return
    try:
        ig_publish.publish(ed, instagram.image_count(ed), instagram.caption(ed))
    except Exception as e:  # noqa: BLE001
        log.error("Instagram paylaşımı başarısız: %s", e)


def cmd_instagram_publish(date: str | None = None) -> None:
    eds = store.load_all()
    ed = next((e for e in eds if e.date == date), None) if date else (eds[0] if eds else None)
    if not ed:
        sys.exit("Sayı bulunamadı")
    from . import ig_publish, instagram

    if not ig_publish.enabled():
        sys.exit("INSTAGRAM_ACCESS_TOKEN tanımlı değil")
    print(ig_publish.publish(ed, instagram.image_count(ed), instagram.caption(ed)))


def cmd_instagram(date: str | None = None) -> None:
    from . import instagram

    eds = store.load_all()
    ed = next((e for e in eds if e.date == date), None) if date else (eds[0] if eds else None)
    if not ed:
        sys.exit("Sayı bulunamadı")
    instagram.render(ed)
    site.build()


def cmd_sample() -> None:
    from .sample import sample_edition

    ed = sample_edition()
    store.save(ed)
    try:
        cmd_instagram(ed.date)
    except Exception as e:  # noqa: BLE001
        log.error("Instagram görselleri üretilemedi: %s", e)
        site.build()
    log.info("Örnek sayı üretildi: %s", settings.public_dir)


def _next_run(now: datetime) -> datetime:
    hh, mm = (int(x) for x in settings.run_at.split(":"))
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return target if target > now else target + timedelta(days=1)


def cmd_schedule() -> None:
    tz = ZoneInfo(settings.timezone)
    site.build()  # konteyner açılınca mevcut sayılarla siteyi hazırla
    while True:
        nxt = _next_run(datetime.now(tz))
        log.info("Sonraki çalışma: %s", nxt.isoformat())
        time.sleep(max(1, (nxt - datetime.now(tz)).total_seconds()))
        for attempt in range(3):
            try:
                cmd_run()
                break
            except Exception as e:  # noqa: BLE001
                log.exception("Çalışma başarısız (deneme %d/3): %s", attempt + 1, e)
                time.sleep(600)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # httpx istek URL'lerini INFO seviyesinde yazar; GET isteklerinde erişim anahtarı loglara düşmesin
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    args = sys.argv[1:] or ["run"]
    cmd, rest = args[0], args[1:]
    if cmd == "run":
        cmd_run(rest[0] if rest else None)
    elif cmd == "build":
        site.build()
    elif cmd == "instagram":
        cmd_instagram(rest[0] if rest else None)
    elif cmd == "instagram-publish":
        cmd_instagram_publish(rest[0] if rest else None)
    elif cmd == "sample":
        cmd_sample()
    elif cmd == "schedule":
        cmd_schedule()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
