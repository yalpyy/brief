"""E-posta gönderimi. EMAIL_ENABLED=false iken hiçbir şey göndermez.

Abone listesi ve gönderim altyapısı hazır olduğunda burası bağlanacak.
Desteklenen sağlayıcılar: smtp (herhangi bir SMTP sunucusu) ve resend.
"""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

import httpx

from .config import settings
from .models import Edition

log = logging.getLogger(__name__)


def send_edition(ed: Edition, html: str, text: str, recipients: list[str], subject: str) -> int:
    if not settings.email_enabled:
        log.info("E-posta kapalı (EMAIL_ENABLED=false); sayı #%d gönderilmedi", ed.number)
        return 0
    if not recipients:
        log.info("Alıcı yok")
        return 0
    sent = 0
    for to in recipients:
        try:
            _send_one(to, subject, html, text)
            sent += 1
        except Exception as e:  # noqa: BLE001
            log.error("Gönderilemedi (%s): %s", to, e)
    return sent


def _send_one(to: str, subject: str, html: str, text: str) -> None:
    unsubscribe = f"{settings.site_url}/abonelik/iptal"
    if settings.email_provider == "resend":
        r = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": settings.email_from,
                "to": [to],
                "subject": subject,
                "html": html,
                "text": text,
                "headers": {"List-Unsubscribe": f"<{unsubscribe}>"},
            },
            timeout=20,
        )
        r.raise_for_status()
        return
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = to
    msg["Subject"] = subject
    msg["List-Unsubscribe"] = f"<{unsubscribe}>"
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as s:
        s.starttls()
        if settings.smtp_user:
            s.login(settings.smtp_user, settings.smtp_password)
        s.send_message(msg)
