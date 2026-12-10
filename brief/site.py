"""Statik siteyi public/ klasörüne üretir (TR: /, EN: /en/)."""
from __future__ import annotations

import shutil
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import store
from .config import settings
from .i18n import T, human_date
from .models import Edition

PKG = Path(__file__).resolve().parent
env = Environment(
    loader=FileSystemLoader(PKG / "templates" / "site"),
    autoescape=select_autoescape(["html"]),
)

HOME = {"tr": "/", "en": "/en/"}
EDITION = {"tr": "/sayi/{d}/", "en": "/en/issue/{d}/"}
ARCHIVE = {"tr": "/arsiv/", "en": "/en/archive/"}
PRIVACY = {"tr": "/gizlilik/", "en": "/en/privacy/"}


def _write(out: Path, path: str, html: str) -> None:
    target = out / path.lstrip("/") / "index.html" if path.endswith("/") else out / path.lstrip("/")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")


def _ctx(lang: str, path: str, alt_tr: str, alt_en: str, title: str, description: str, og_image=None) -> dict:
    return dict(
        t=T[lang], home=HOME[lang], path=path, alt_tr=alt_tr, alt_en=alt_en, title=title,
        description=description, og_image=og_image, site_url=settings.site_url,
        instagram=settings.instagram, year=datetime.now().year,
    )


def _summary(e: Edition, lang: str) -> dict:
    stories = e.stories
    return dict(
        number=e.number,
        date_h=human_date(e.date, lang),
        href=EDITION[lang].format(d=e.date),
        lead=stories[0][f"title_{lang}"] if stories else "",
        more=" · ".join(s[f"short_{lang}"] for s in stories[1:4]),
    )


def _og_image(ed: Edition) -> str | None:
    p = settings.public_dir / "instagram" / ed.date / "01.png"
    return f"/instagram/{ed.date}/01.png" if p.exists() else None


def build(out: Path | None = None) -> Path:
    out = out or settings.public_dir
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PKG / "static", out / "static", dirs_exist_ok=True)
    eds = store.load_all()  # en yeni başta

    for lang in ("tr", "en"):
        t = T[lang]
        # Sayı sayfaları
        for i, ed in enumerate(eds):
            path = EDITION[lang].format(d=ed.date)
            newer = eds[i - 1] if i > 0 else None
            older = eds[i + 1] if i + 1 < len(eds) else None
            lead = ed.stories[0][f"title_{lang}"] if ed.stories else ""
            html = env.get_template("edition.html").render(
                **_ctx(lang, path, EDITION["tr"].format(d=ed.date), EDITION["en"].format(d=ed.date),
                       f"{t['issue']} #{ed.number} · {human_date(ed.date, lang)} · brief.", lead, _og_image(ed)),
                ed=ed, date_h=human_date(ed.date, lang), headline=lead,
                prev=EDITION[lang].format(d=older.date) if older else None,
                next=EDITION[lang].format(d=newer.date) if newer else None,
            )
            _write(out, path, html)

        # Ana sayfa
        latest = eds[0] if eds else None
        html = env.get_template("index.html").render(
            **_ctx(lang, HOME[lang], HOME["tr"], HOME["en"], f"brief. · {t['slogan']}", t["desc"],
                   _og_image(latest) if latest else None),
            ed=latest, date_h=human_date(latest.date, lang) if latest else "",
            headline=None, earlier=[_summary(e, lang) for e in eds[1:6]],
        )
        _write(out, HOME[lang], html)

        # Arşiv
        html = env.get_template("archive.html").render(
            **_ctx(lang, ARCHIVE[lang], ARCHIVE["tr"], ARCHIVE["en"], f"{t['archive']} · brief.", t["desc"]),
            items=[_summary(e, lang) for e in eds],
        )
        _write(out, ARCHIVE[lang], html)

        # Gizlilik
        html = env.get_template("privacy.html").render(
            **_ctx(lang, PRIVACY[lang], PRIVACY["tr"], PRIVACY["en"], f"{t['privacy']} · brief.", t["desc"]),
        )
        _write(out, PRIVACY[lang], html)

        # RSS
        _write(out, f"{HOME[lang]}rss.xml", rss(eds[:30], lang))
    return out


def rss(eds: list[Edition], lang: str) -> str:
    t = T[lang]
    items = []
    for ed in eds:
        link = settings.site_url + EDITION[lang].format(d=ed.date)
        y, m, d = (int(x) for x in ed.date.split("-"))
        pub = format_datetime(datetime(y, m, d, 4, 0, tzinfo=timezone.utc))
        body = "".join(
            f"<h3>{escape(s[f'title_{lang}'])}</h3><p>{escape(s[f'summary_{lang}'])}</p>"
            f"<p><a href=\"{escape(s.url)}\">{t['source']}: {escape(s.domain)}</a></p>"
            for s in ed.stories
        )
        title = f"{t['issue']} #{ed.number} · {human_date(ed.date, lang)}"
        items.append(
            f"<item><title>{escape(title)}</title><link>{link}</link><guid>{link}</guid>"
            f"<pubDate>{pub}</pubDate><description>{escape(body)}</description></item>"
        )
    home = settings.site_url + HOME[lang]
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>brief.</title><link>{home}</link><description>{escape(t['slogan'])}</description>"
        f"<language>{lang}</language>{''.join(items)}</channel></rss>\n"
    )
