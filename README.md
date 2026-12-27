# NeHaberÖzet — X Haber Botu

**Profil:** NeHaberÖzet · @nehaberozet (alınmışsa @nehaberozettr; değiştirirsen `brand.py` içindeki `HANDLE` satırını güncelle)

| Saat (TR) | Ne atar |
|---|---|
| 10:00 | ⚡ Sabah flaşı: dün 22:00'den bu yana öne çıkan haberler: X'te 4, Instagram'da 6 (`window=12`) |
| 14:00 · 18:00 | ⚡ Kısa flaş: son saatlerin en önemli haberleri: X'te 4, Instagram'da 6 |
| 22:00 | 🗓 Günün Özeti: kategorili gönderi (Premium yoksa flood) + tarihli "Günün Özeti" kartı |

## 1) Profili hazırla
- **Profil fotoğrafı:** `gorseller/logo.png`
- **Kapak:** `gorseller/kapak.png` (1500×500)
- **Ad:** NeHaberÖzet
- **Bio:** `Ne haber? Kısaca özetledik. Gün içinde kısa flaşlar, her gece günün özeti tek gönderide. Takip edin, bildirimleri açın 🔔`
- **Konum:** İstanbul, Türkiye
- Ayarlar → Hesabın → **Otomatik hesap etiketi** ile bot olduğunu belirt (X kuralları).

**X Premium:** Gece özeti örnekteki gibi TEK uzun gönderi olarak gider. 280 karakterden uzun gönderi
için Premium gerekir. Premium almazsan GitHub repo → Settings → Secrets and variables → Actions →
**Variables** sekmesine `LONG_POST` = `0` ekle; özet o zaman kategorilere bölünmüş flood olarak gider.

## 2) Anahtarlar
1. **X:** console.x.com → App oluştur → User authentication → **Read and write** → Keys and tokens'tan
   API Key, API Key Secret, Access Token, Access Token Secret. Billing'den $5–10 kredi yükle.
   (Access Token'ı izin "Read and write" olduktan sonra üret.)
2. **Claude:** console.anthropic.com → API Keys.

## 3) GitHub'a yükle
1. github.com/new → private repo.
2. Klasördeki her şeyi yükle (`fonts/`, `gorseller/`, `.github/workflows/` dahil).
   `.github` görünmezse: Add file → Create new file → `.github/workflows/gunluk-haber.yml` yaz, içeriği yapıştır.
3. Settings → Secrets and variables → Actions → **Secrets**: `ANTHROPIC_API_KEY`, `X_API_KEY`,
   `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET`.

## 4) Test → yayın
Actions → "NeHaberOzet Botu" → **Run workflow**:
- `mode = flash`, `dry_run = 1` → log'da flaş tweeti gör
- `mode = daily`, `dry_run = 1` → log'da gün özetini gör
- Beğendiysen `dry_run = 0` ile bir kez gerçek paylaşım yap. Sonrası otomatik.

## Maliyet (Ekim 2026, X pay-per-use)
Linksiz tweet ≈ $0.015. Günde 3 flaş + 1 özet (+ görsel yükleme) ≈ **ayda $2–4**.
Premium yoksa flood ~8 tweet olur → ≈ ayda $5–6. Claude (Haiku) birkaç sent. GitHub Actions ücretsiz.

## Değiştirmek istersen
- Saatler: cron-job.org'daki görevler (GitHub'ın kendi zamanlayıcısı gecikebildiği için kullanılmıyor).
  Her görev `workflow_dispatch` ile `mode`, `window`, `dry_run=0` gönderir.
- Kategoriler / kaynaklar / madde sayıları: `bot.py` üstündeki `SOURCES`, `BACKUP`, `DAILY_ITEMS`.
- Renkler, slogan, kart tasarımı: `brand.py`.

## Hatalar
- **403:** App izni "Read and write" değil veya token eski → token'ı yenile.
- **402 / Credits:** X kredisi bitti.
- **Haber bulunamadı:** RSS adresi değişmiş olabilir.
- GitHub 60 gün işlem olmayan repoda zamanlamayı durdurabilir → Actions'tan tekrar etkinleştir.

## Haber görselleri (manşet kartları)
- **Flaş tweetler:** en önemli haber için 1 yatay manşet kartı (fotoğraf + kategori + manşet).
- **Gece özeti:** "Günün Özeti" kartı + günün en önemli 3 haberinin manşet kartı (4'lü görsel).
- Fotoğraflar **Pixabay**'den gelir (ücretsiz, ticari kullanım serbest, kaynak göstermek zorunlu değil).
  1. pixabay.com → ücretsiz hesap → pixabay.com/api/docs → giriş yapınca sayfada **key** görünür
  2. GitHub → Settings → Secrets → Actions → `PIXABAY_API_KEY` ekle
  Anahtar eklemezsen kartlar fotoğrafsız, sarı desenli çıkar; bot yine çalışır.
- ⚠️ Haber sitelerinin (NTV, AA, DHA vb.) kendi fotoğraf/videolarını otomatik paylaşma:
  telif bildirimi gelir, tekrarlanırsa X hesabı askıya alır.

## Instagram Reels ve Story
Her paylaşımda karuselin yanında haber kartlarından otomatik **Reels** videosu (dikey, ~20 sn) ve ilk
haberin **Story**'si de paylaşılır. Video, Instagram indirebilsin diye 1 saatliğine litterbox.catbox.moe'ye
(olmazsa tmpfiles.org) yüklenir. Kapatmak için Variables: `IG_REELS` = `0`, `IG_STORY` = `0`.
Açıklamalara habere uygun bir yorum sorusu (💬) ve Instagram aramasında çıkmak için arama ifadeleri (🔎) eklenir.

### Reels müziği
Flaşlarda ana gönderi müzikli Reels'tir (Reels olmazsa karusele döner; `REELS_MAIN` = `flash`).
Müzik: flaşta `ses/flas.mp3.enc` (Breaking News), gün/hafta özetinde `ses/ozet.mp3.enc` (News Music) — Pixabay, nastelbom; depoda şifreli, `ses_coz.py` açar.
koyman yeterli). Dosya yoksa bot saat tıkırtılı bir haber fonu kendisi üretir.

## Haftanın Özeti (Pazar)
Her gece gün özeti `hafta.json` arşivine eklenir (GitHub Actions önbelleği). **Pazar 14:00 flaşı** yerine
haftanın en önemli 10 haberi paylaşılır: X'te numaralı flood, Instagram'da 5 fotoğraflı manşet + liste
slaytları + Reels. En az 3 günlük arşiv birikmeden normal flaş gider. Kapatmak için Variables: `HAFTALIK` = `0`.
Elle denemek: Run workflow → `mode = haftalik`, `dry_run = 1`.

## Kendi fotoğraf arşivimiz (`gorseller/konu/`)
Bir konunun haberinde stok fotoğraftan önce bu klasördeki fotoğraflar kullanılır (kartta "Temsili" yazar).
- `gorseller/konu/kar/` → kar, tipi, buzlanma, kar tatili haberleri
- Bir konuya fotoğraf eklemek için ilgili klasöre JPG at. Yeni konu için klasör aç ve `bot.py` içindeki
  `KONULAR` listesine anahtar kelimelerini ekle (ya da Claude'a "şu konu için de kullan" de).

## Etkileşim artırıcılar
- **Cebinize etkisi:** Kartlarda manşetin altında, haberdeki rakamlarla hesaplanan kısa satır
  (ör. "50 litrelik depo 105 TL ucuz"). Rakam yoksa yazılmaz.
- **Reels kancası:** Reels'in ilk karesinde dev harflerle en çarpıcı haber (ör. "MOTORİNE İNDİRİM GELDİ").
- **Haftalık rapor:** Her Pazar 22:00 özetinden sonra son 7 günün Instagram istatistikleri (tür/saat/en iyi
  gönderiler + öneriler) GitHub'da **Issues** sekmesinde rapor olarak açılır. Elle: `mode = rapor`.
  Kapatmak: Variables `RAPOR` = `0`.
