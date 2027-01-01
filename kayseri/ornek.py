"""Yalnız deneme dalında: bu sabah 10.00 turu yeni kuralla nasıl sonuçlanırdı. Video ve açıklama üretir, hiçbir şey paylaşmaz."""
import datetime

from kayseri import foto, haber, kural, video  # noqa: F401  (kural: canlıdaki kaynak ve tarih kuralları)

simdi = datetime.datetime.now(haber.TR).replace(hour=10, minute=4, second=0, microsecond=0)
# 27 Aralık'ta paylaşılan haber: yeni 10 günlük geçmişte duruyor olurdu
gecmis = haber.gecmis_oku() + [{"t": "2026-12-27T13:50:00+03:00", "baslik": "Kayserispor Ömer Erdoğan ile prensipte anlaştı", "kaynak_basliklar": []}]
k, olay = haber.sec(simdi, 17, gecmis, yedek=True)
if not k:
    raise SystemExit("[örnek] uygun haber bulunamadı")
k["fotolar"] = foto.bul(k, olay)
video.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
with open("_kayseri/ornek_aciklama.txt", "w", encoding="utf-8") as f:
    f.write(haber.aciklama(k, olay, "KAYSERİ GÜNDEMİ"))
