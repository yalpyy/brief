# brief.

> Sabah kahvenden önce yapay zekâ ve teknoloji gündemi.
> AI and tech news before your morning coffee.

Her sabah otomatik hazırlanan TR/EN yapay zekâ ve teknoloji bülteni: statik site, RSS ve Instagram carousel görselleri. E-posta altyapısı hazır ama kapalı.

## Nasıl çalışır?

Her gün `BRIEF_RUN_AT` saatinde (varsayılan 06:15, İstanbul):

1. **Topla:** Hacker News (son 24 saat, puanı ≥ 60) ve `sources.toml` içindeki RSS kaynakları.
2. **Seç:** LLM, adayları önem sırasına koyar (6 ana + 4 kısa haber, yedekleriyle).
3. **Oku:** Kaynak sayfanın ana metni çıkarılır. Okunamayanlar "Ayrıca gündemde" listesine düşer.
4. **Yaz:** LLM her haber için TR ve EN başlık, kısa başlık, özet ve "Neden önemli?" satırı yazar.
5. **Yayınla:** `public/` altında statik site, RSS ve `instagram/YYYY-MM-DD/` (PNG'ler ve `caption.txt`) üretilir.
6. **E-posta:** `EMAIL_ENABLED=true` olana kadar atlanır.

### LLM maliyeti

`LLM_PROVIDERS=gemini,claude`: önce Gemini (Google AI Studio ücretsiz katmanı) denenir. Hata ya da kota durumunda Claude Haiku 5.5'e geçilir (her gün kullanılsa ayda yaklaşık 0,35 $). Sadece birini kullanmak için listeyi `gemini` ya da `claude` yap.

## Sayfalar

| | TR | EN |
|---|---|---|
| Ana sayfa | `/` | `/en/` |
| Sayı | `/sayi/2026-12-10/` | `/en/issue/2026-12-10/` |
| Arşiv | `/arsiv/` | `/en/archive/` |
| Gizlilik | `/gizlilik/` | `/en/privacy/` |
| RSS | `/rss.xml` | `/en/rss.xml` |
| Instagram | `/instagram/2026-12-10/01.png …` | |

## Yerelde deneme

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt && python -m playwright install chromium
cp .env.example .env            # anahtarları doldur
python -m brief sample          # API anahtarsız örnek sayı (tasarım önizleme)
python -m brief run             # gerçek sayı üret
python -m http.server -d public 8000
pytest -q
```

## Coolify ile kurulum

1. Kodu private GitHub reposuna yükle. Coolify'da **New Resource → Docker Compose** ile repoyu seç.
2. **Environment Variables** bölümüne en az `GEMINI_API_KEY` gir. İstersen `ANTHROPIC_API_KEY` ve `BRIEF_INSTAGRAM` değerlerini de ekle.
3. `web` servisine alan adı olarak `https://brief.yalpyy.dev` ver. Coolify HTTPS sertifikasını otomatik alır.
4. DNS'te `brief.yalpyy.dev` için sunucu IP'sine bir **A kaydı** ekle.
5. Deploy et. İlk sayıyı beklemeden üretmek için Coolify'da worker konteynerinin terminalinden `python -m brief run` çalıştır.

Veriler `brief-data` volume'ünde (sayı JSON'ları), site `brief-public` volume'ünde durur.

## Instagram

Her sabah `https://brief.yalpyy.dev/instagram/<tarih>/` altında 8 görsel (PNG ve JPEG: kapak, 6 haber, kapanış) ve `caption.txt` üretilir.

**Otomatik paylaşım:** `INSTAGRAM_ACCESS_TOKEN` tanımlıysa sistem, sayı hazır olunca carousel'i resmî Instagram API'si (graph.instagram.com) üzerinden paylaşır. Anahtar Meta geliştirici panelinden, Instagram ürünü eklenmiş bir uygulamada "Generate access token" ile alınır (izinler: `instagram_business_basic`, `instagram_business_content_publish`). Anahtar 60 gün geçerlidir; sistem 7 günde bir kendisi yeniler. Elle paylaşmak için: `python3 -m brief instagram-publish [tarih]`. Aynı gün ikinci kez paylaşım yapılmaz.

## Kaynak eklemek

`sources.toml` dosyasına yeni bir `[[rss]]` bloğu ekle ve yeniden deploy et.

## Yayın ilkeleri

- Özetler kaynak metinden kopyalanmaz, kendi cümlelerimizle ve kısa yazılır. Her haber orijinal kaynağa bağlantı verir.
- Haber görseli kullanılmaz. Instagram görselleri yalnızca metin ve kendi tasarım öğelerimizden oluşur.
- Sitede yapay zekâ desteği açıkça belirtilir.
- Gizlilik/KVKK metni `/gizlilik/` sayfasındadır.
