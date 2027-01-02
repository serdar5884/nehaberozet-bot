"""Yalnız deneme dalında: canlı akış haber bulamazsa aynı tasarımı 31 Aralık'ın Tomarza kartıyla çizer. Paylaşım yapmaz."""
import datetime
import os

from kayseri import siren as kar_ekrani


def m(u, v, a, s):
    return {"simge": s, "ust": u, "vurgu": v, "alt": a}


k = {"tarih": datetime.date(2026, 12, 31), "ust": "Tomarza'da yol kapandı", "vurgu": "Kar ve tipi", "yaprak": ["Ulaşım", "Kapandı"],
     "baslik": "Tomarza-Tufanbeyli karayolu kar ve tipi nedeniyle ulaşıma kapatıldı", "ozet": "Tomarza'nın Arslantaş Mahallesi'nde kar ve tipi etkili oldu.",
     "maddeler": [m("Tomarza ile", "Arslantaş'ta", "etkili oldu", "kar"), m("Tufanbeyli karayolu", "ulaşıma", "kapatıldı", "yol"),
                  m("Sürücülerin bu", "güzergahı", "kullanmaması istendi", "uyari")],
     "ses": "Tomarza'da yol kapandı. Kar ve tipi Tomarza ile Arslantaş'ta etkili oldu. Tufanbeyli karayolu ulaşıma kapatıldı. "
            "Sürücülerin bu güzergahı kullanmaması istendi."}
if not os.path.exists("_kayseri/kayseri.mp4"):
    print("[deneme] canlı akıştan video çıkmadı; 31 Aralık Tomarza kartı çiziliyor")
    kar_ekrani.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
