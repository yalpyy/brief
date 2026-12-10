"""API anahtarı olmadan tasarımı denemek için örnek sayı. İçerik kurgusaldır."""
from __future__ import annotations

from datetime import date

from .models import Edition, Link, Story

_TOP = [
    ("AI", "Örnek Lab yeni açık ağırlıklı dil modelini yayımladı", "Example Lab releases a new open-weights language model",
     "Örnek Lab yeni açık modelini yayımladı", "Example Lab ships new open model"),
    ("Güvenlik", "Popüler bir paket yöneticisinde tedarik zinciri açığı kapatıldı", "Supply-chain flaw patched in a popular package manager",
     "Paket yöneticisinde tedarik zinciri açığı", "Package manager supply-chain flaw patched"),
    ("Donanım", "Yeni nesil yapay zekâ hızlandırıcısı enerji verimliliğini ikiye katlıyor", "Next-gen AI accelerator doubles energy efficiency",
     "Yeni hızlandırıcı verimliliği ikiye katlıyor", "New accelerator doubles efficiency"),
    ("Politika", "AB, yapay zekâ modelleri için şeffaflık rehberini yayımladı", "EU publishes transparency guidance for AI models",
     "AB'den yapay zekâ şeffaflık rehberi", "EU AI transparency guidance"),
    ("Altyapı", "Bulut sağlayıcısı nesne depolama fiyatlarını güncelliyor", "Cloud provider updates object storage pricing",
     "Bulut depolama fiyatları değişiyor", "Cloud storage pricing changes"),
    ("Yazılım", "Kod asistanları için yeni bir açık kıyaslama seti tanıtıldı", "New open benchmark suite for coding assistants",
     "Kod asistanlarına yeni kıyaslama seti", "New benchmark for coding assistants"),
]
_SUM_TR = ("Bu bir örnek özet metnidir ve tasarımı denemek için hazırlanmıştır. Gerçek sayılarda burada kaynak metnin "
           "dört beş cümlelik, kendi cümlelerimizle yazılmış özeti yer alır. İddialar sahiplerine atfedilir ve rakamlar "
           "kaynakta geçtiği şekliyle verilir. Okur, ayrıntılar için her zaman orijinal kaynağa yönlendirilir.")
_SUM_EN = ("This is a sample summary written to preview the design. In real issues, this space holds a four-to-five "
           "sentence summary in our own words. Claims are attributed to their sources and figures are given as reported. "
           "Readers are always pointed to the original source for detail.")


def sample_edition() -> Edition:
    stories = [
        Story(kind="top", url=f"https://example.com/haber-{i}", domain="example.com",
              hn_url="https://news.ycombinator.com/", tag=tag, title_tr=ttr, title_en=ten, short_tr=str_, short_en=sen,
              summary_tr=_SUM_TR, summary_en=_SUM_EN,
              why_tr="Bu satır, haberin okur için neden önemli olduğunu tek cümleyle anlatır.",
              why_en="This line explains in one sentence why the story matters to readers.")
        for i, (tag, ttr, ten, str_, sen) in enumerate(_TOP, 1)
    ]
    for i in range(4):
        stories.append(Story(kind="brief", url=f"https://example.org/kisa-{i}", domain="example.org", tag="AI",
                             title_tr=f"Örnek kısa haber {i + 1}", title_en=f"Sample brief {i + 1}",
                             short_tr=f"Örnek kısa haber {i + 1}", short_en=f"Sample brief {i + 1}",
                             summary_tr="Kısa haberler iki cümleyle özetlenir. Ayrıntı kaynakta.",
                             summary_en="Briefs are summarized in two sentences. Details at the source."))
    return Edition(number=1, date=date.today().isoformat(), stories=stories,
                   also=[Link(title="Örnek: özetlenemeyen ama öne çıkan bir bağlantı", url="https://example.net/",
                              domain="example.net", hn_url="https://news.ycombinator.com/")],
                   writer_model="sample")
