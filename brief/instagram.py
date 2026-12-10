"""Instagram carousel görsellerini (1080x1350 PNG) ve caption metnini üretir.

Çıktı: public/instagram/YYYY-MM-DD/{01..NN}.png ve caption.txt
"""
from __future__ import annotations

import logging
import os
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .config import settings
from .i18n import day_month, human_date, tr_genitive
from .models import Edition

log = logging.getLogger(__name__)
PKG = Path(__file__).resolve().parent
env = Environment(loader=FileSystemLoader(PKG / "templates" / "instagram"), autoescape=select_autoescape(["html"]))

HASHTAGS = "#yapayzeka #teknoloji #ai #yazılım #teknolojihaberleri #brief"


def _fit(n: int, steps: list[tuple[int, int]]) -> int:
    """Karakter sayısına göre font boyutu seçer: [(max_karakter, px), ...]."""
    for limit, px in steps:
        if n <= limit:
            return px
    return steps[-1][1]


def slides_html(ed: Edition) -> list[str]:
    host = urlparse(settings.site_url).netloc
    date_h = human_date(ed.date, "tr")
    top = ed.top
    base = dict(ed=ed, date_h=date_h, host=host)
    longest = max((len(s.short_tr) for s in top), default=0)
    pages = [
        env.get_template("slide.html").render(
            **base, kind="cover", stories=top,
            cover_title=f"{tr_genitive(day_month(ed.date, 'tr'))} gündemi",
            list_fs=36 if longest <= 48 else 32,
        )
    ]
    for i, s in enumerate(top, 1):
        body = len(s.summary_tr) + len(s.why_tr or "")
        pages.append(
            env.get_template("slide.html").render(
                **base, kind="story", s=s, idx=i, total=len(top),
                hs=_fit(len(s.title_tr), [(45, 76), (70, 66), (999, 58)]),
                ss=_fit(body, [(420, 36), (560, 33), (700, 30), (9999, 27)]),
            )
        )
    pages.append(env.get_template("slide.html").render(**base, kind="outro"))
    return pages


def caption(ed: Edition) -> str:
    lines = [f"brief. · Sayı #{ed.number} · {human_date(ed.date, 'tr')}", ""]
    lines += [f"{i}. {s.title_tr}" for i, s in enumerate(ed.top, 1)]
    if ed.briefs:
        lines += ["", "Kısaca:"] + [f"• {s.short_tr}" for s in ed.briefs]
    lines += ["", f"Detaylar ve kaynaklar: {urlparse(settings.site_url).netloc} (link bio'da)", "", HASHTAGS]
    return "\n".join(lines)


def render(ed: Edition, out_dir: Path | None = None) -> Path:
    from playwright.sync_api import sync_playwright

    out = out_dir or settings.public_dir / "instagram" / ed.date
    out.mkdir(parents=True, exist_ok=True)
    pages = slides_html(ed)
    launch = {}
    if os.getenv("BRIEF_CHROME_PATH"):
        launch["executable_path"] = os.environ["BRIEF_CHROME_PATH"]
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for i, html in enumerate(pages, 1):
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(out / f"{i:02d}.png"), full_page=False)
            # Instagram API yalnızca JPEG kabul ediyor
            page.screenshot(path=str(out / f"{i:02d}.jpg"), full_page=False, type="jpeg", quality=92)
        browser.close()
    (out / "caption.txt").write_text(caption(ed), encoding="utf-8")
    log.info("Instagram: %d görsel → %s", len(pages), out)
    return out


def image_count(ed: Edition) -> int:
    return len(ed.top) + 2  # kapak + haberler + kapanış
