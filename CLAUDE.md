# nehaberozet-bot — NeHaberÖzet Instagram haber botu
- Paylaşım: GitHub Actions (gunluk-haber.yml → bot.py); zamanlama cron-job.org'dan: flaş 10:00, 14:00, 18:00; kategorili günün özeti 22:00 (TR). X paylaşımı durduruldu (kod arşivde, silinmedi); yalnızca Instagram.
- Dosyalar: bot.py (haber seçimi ve özet), insta.py (Instagram), brand.py (sarı tema, HANDLE), rapor.py (haftalık rapor), gecmis.json (tekrar önleme).
- İçerik: Türk ajansları (AA, İHA, DHA, ANKA); ağırlık Türkiye haberleri; akaryakıt zam/indirim haberi her zaman öncelikli; önemsiz haber elenir.
- Görsel kuralları: Türkiye haberinde yabancı ülke fotoğrafı yok; açık giyimli kadın fotoğrafı yok; Türkiye para haberinde TL, seçim haberinde Türk sandığı; Wikimedia Commons ve ücretsiz stok foto, ajans fotoğrafı yok.
- Reels: canlı konuşan Türkçe erkek sesi; müzik Pixabay (nastelbom).
- Güvenlik: anahtarlar yalnızca GitHub Secrets'ta; sohbete token yazılmaz; başka hesaplara otomatik yorum yok.
- Actions: dispatch'ten sonra bekleme döngüsü yok; sonucu kısa bir sorguyla sonra kontrol et.
- Okul tatili: okul-tatili.yml → okul_tatil.py (tarama + Claude teyidi, bugunhavanasil'den uyarlandı) + okul_kart.py (sarı tasarım; ana gönderi sesli+müzikli Reels, olmazsa carousel; + hikâye); kış ayları 18:00-01:00, 20 dk'da bir; elle düzeltmeler bugunhavanasil/okul_elle.json'dan okunur; teyit edilmeyen il paylaşılmaz.
- Haftanın Özeti (Pazar 14:00): arşivdeki eski haberler göreli zamanla (yarın/bugün/bu akşam) yazılmaz; gerçek tarih + geçmiş zaman (ör. "Ankara'da 11 Aralık'ta okullar tatil oldu"). Son kontrol: tarihle_duzelt() kalan göreli ifadeyi yeniden yazdırır, olmazsa siler; rozeti kaldırır.
