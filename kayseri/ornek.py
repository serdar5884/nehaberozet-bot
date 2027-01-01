"""Yalnız deneme dalında: bu sabah 10.00 turu yeni kuralla nasıl sonuçlanırdı. Video ve açıklama üretir, hiçbir şey paylaşmaz."""
import datetime

from kayseri import foto, haber, kural, video  # noqa: F401  (kural: canlıdaki kaynak ve tarih kuralları)

simdi = datetime.datetime.now(haber.TR).replace(hour=10, minute=4, second=0, microsecond=0)
k, olay = haber.sec(simdi, 17, haber.gecmis_oku(), yedek=True)
if not k:
    raise SystemExit("[örnek] uygun haber bulunamadı")
k["fotolar"] = foto.bul(k, olay)
video.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
with open("_kayseri/ornek_aciklama.txt", "w", encoding="utf-8") as f:
    f.write(haber.aciklama(k, olay, "KAYSERİ GÜNDEMİ"))
