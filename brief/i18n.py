from __future__ import annotations

MONTHS_TR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

T = {
    "tr": {
        "lang": "tr",
        "slogan": "Sabah kahvenden önce yapay zekâ ve teknoloji gündemi.",
        "desc": "Yapay zekâ ve teknolojinin son 24 saati, beş dakikada. Her sabah, kaynaklarıyla.",
        "issue": "Sayı",
        "top": "Günün haberleri",
        "briefs": "Kısaca",
        "also": "Ayrıca gündemde",
        "also_note": "Öne çıktı ama kaynağını özetleyemedik.",
        "why": "Neden önemli?",
        "source": "Kaynak",
        "discussion": "HN tartışması",
        "archive": "Arşiv",
        "privacy": "Gizlilik",
        "rss": "RSS",
        "prev": "Önceki sayı",
        "next": "Sonraki sayı",
        "toc": "Bu sayıda",
        "latest": "Son sayı",
        "earlier": "Önceki sayılar",
        "subscribe_soon": "E-posta bülteni çok yakında. Şimdilik RSS ile takip edebilirsin.",
        "ai_note": "Özetler yapay zekâ desteğiyle hazırlanır ve editoryal kurallarla denetlenir. Her haber orijinal kaynağına bağlantı verir; ayrıntı ve doğruluk için kaynağı okuyun.",
        "read_time": "5 dakikalık okuma",
        "read_cta": "Bugünün sayısını oku",
        "switch": "English",
        "cover_title": "{day}'ın gündemi",
        "swipe": "Kaydır",
        "editions_count": "{n} sayı",
    },
    "en": {
        "lang": "en",
        "slogan": "AI and tech news before your morning coffee.",
        "desc": "The last 24 hours of AI and tech, in five minutes. Every morning, with sources.",
        "issue": "Issue",
        "top": "Top stories",
        "briefs": "In brief",
        "also": "Also making the rounds",
        "also_note": "Trending, but we couldn't summarize the source.",
        "why": "Why it matters",
        "source": "Source",
        "discussion": "HN discussion",
        "archive": "Archive",
        "privacy": "Privacy",
        "rss": "RSS",
        "prev": "Previous issue",
        "next": "Next issue",
        "toc": "In this issue",
        "latest": "Latest issue",
        "earlier": "Earlier issues",
        "subscribe_soon": "Email edition coming soon. Follow along via RSS for now.",
        "ai_note": "Summaries are AI-assisted and checked against editorial rules. Every story links to its original source; read it for full detail and accuracy.",
        "read_time": "5-minute read",
        "read_cta": "Read today's issue",
        "switch": "Türkçe",
        "cover_title": "{day}",
        "swipe": "Swipe",
        "editions_count": "{n} issues",
    },
}


def human_date(iso: str, lang: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    if lang == "tr":
        return f"{d} {MONTHS_TR[m - 1]} {y}"
    return f"{MONTHS_EN[m - 1]} {d}, {y}"


def day_month(iso: str, lang: str) -> str:
    _, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS_TR[m - 1]}" if lang == "tr" else f"{MONTHS_EN[m - 1]} {d}"


def tr_genitive(word: str) -> str:
    """'9 Aralık' -> "9 Aralık'ın" gibi Türkçe tamlama eki (son kelimenin ünlüsüne göre)."""
    vowels = "aıoueiöü"
    last = next((ch for ch in reversed(word.lower()) if ch in vowels), "a")
    suffix = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[last]
    if word[-1].lower() in vowels:
        suffix = "n" + suffix
    return f"{word}'{suffix}"
