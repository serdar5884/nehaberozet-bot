"""Yalnız deneme dalında: Gemini yokken yedek yazar. Haber kaynakları cevap vermediği için 31 Aralık 10.00 turu
dünkü Tomarza kar haberinin iki sayfasıyla yeniden oynatılır. Hiçbir şey paylaşılmaz."""
import datetime
import os

from kayseri import gemini, haber, kaynak, kural, video, yedek  # noqa: F401

simdi = datetime.datetime(2026, 12, 31, 10, 4, tzinfo=haber.TR)
ilk = datetime.datetime(2026, 12, 30, 22, 23, tzinfo=haber.TR)
SAYFALAR = [
    ("Mynet", "mynet.com", "ulusal", "Tomarza-Tufanbeyli Karayolu'na kar ve tipi engeli", "https://www.mynet.com/haber/tomarza-tufanbeyli-karayolu-na-kar-ve-tipi-engeli-110107327261"),
    ("Aksiyon", "aksiyon.com.tr", "ulusal", "Tomarza-Tufanbeyli yolu yoğun kar ve tipi nedeniyle yeniden kapatıldı", "https://www.aksiyon.com.tr/tomarza-tufanbeyli-yolu-yogun-kar-ve-tipi-nedeniyle-yeniden-kapatildi-423637"),
    ("Kayseri Anadolu Haber", "kayserianadoluhaber.com.tr", "yerel", "Ekiplerin açtığı yolu tipi kapattı", "https://www.kayserianadoluhaber.com.tr/kayseri-de-ayni-bolgede-bir-kez-daha-alarm-ekiplerin-actigi-yolu-tipi-kapatti/207163"),
]
H = [{"site": s, "alan": a, "tur": tur, "baslik": b, "link": u, "ozet": "", "t": ilk} for s, a, tur, b, u in SAYFALAR]
olay = {"haberler": H, "n": len(H), "siteler": [h["site"] for h in H], "ilk": ilk}
kaynak.EN_ESKI_SAAT = 60
kaynak.guncel_olaylar = lambda saat, s: [dict(olay)]
try:
    k, o = haber.sec(simdi, 24, [])
finally:
    print("[ölçüm] metin uzunlukları:", [len(m["metin"]) for m in olay.get("metinler", [])])
    print("[ölçüm] kullanım:", gemini.KULLANIM, "toplam", sum(g + c for _, g, c in gemini.KULLANIM))
if not k:
    raise SystemExit(0)
os.makedirs("_kayseri", exist_ok=True)
k["fotolar"] = []
video.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
metin = haber.aciklama(k, o, "KAYSERİ GÜNDEMİ")
print("---- açıklama ----\n" + metin)
open("_kayseri/ornek_aciklama.txt", "w", encoding="utf-8").write(metin)
