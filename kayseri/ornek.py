"""Yalnız deneme dalında: Gemini yokken yedek yazar. Gemini anahtarı bilerek verilmez; hiçbir şey paylaşılmaz."""
import datetime
import os

from kayseri import gemini, haber, kural, video, yedek  # noqa: F401

simdi = datetime.datetime.now(haber.TR)
gecmis = haber.gecmis_oku()
try:
    k, olay = haber.sec(simdi, 24, gecmis)
    if not k:                      # örnek gösterebilmek için sabah kuralıyla bir daha
        print("[deneme] normal eşikte haber çıkmadı, sabah kuralıyla bir daha")
        haber.EN_AZ_PUAN = 4
        haber.SEC = haber.SEC.replace("SADECE JSON:", "SABAH KURALI: büyük bir olay yoksa boş liste döndürme; güncel ve zararsız bir gündelik Kayseri haberi seç. Tören, ziyaret, siyaset, reklam, suç ve ölüm haberi yine seçme.\nSADECE JSON:")
        k, olay = haber.sec(simdi, 24, gecmis)
finally:
    print("[ölçüm] kullanım:", gemini.KULLANIM, "toplam", sum(g + c for _, g, c in gemini.KULLANIM))
if not k:
    raise SystemExit(0)
os.makedirs("_kayseri", exist_ok=True)
k["fotolar"] = []
video.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
metin = haber.aciklama(k, olay, "KAYSERİ GÜNDEMİ")
print("---- açıklama ----\n" + metin)
open("_kayseri/ornek_aciklama.txt", "w", encoding="utf-8").write(metin)
