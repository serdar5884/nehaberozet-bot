"""Yalnız deneme dalında: canlı akış haber bulamazsa aynı tasarımı 31 Aralık'ın Tomarza kartıyla çizer. Paylaşım yapmaz."""
import datetime
import os

from kayseri import siren as kar_ekrani


def m(u, v, a, s):
    return {"simge": s, "ust": u, "vurgu": v, "alt": a}


# bugün (2 Ocak) canlıda seçilen gerçek haberin kartı
k = {"tarih": datetime.date(2027, 1, 2), "ust": "Kartal Katlı Kavşağı'nda", "vurgu": "İlk etap açılıyor", "yaprak": ["Pazartesi", "açılacak"],
     "baslik": "Kartal Katlı Kavşağı'nda Akansu tarafı pazartesi günü trafiğe açılıyor", "ozet": "Asfaltlama sonrası Akansu tarafı trafiğe açılacak.",
     "maddeler": [m("Asfaltlama sonrası", "Akansu tarafı", "trafiğe açılacak", "yol"), m("Sürücüler Tacettin Bulvarı'ndan", "rahatça geçiş", "yapabilecek", "araba"),
                  m("Düzenlemeyle bölge", "trafiğinin rahatlaması", "hedefleniyor", "trafik")],
     "ses": "Kartal Katlı Kavşağı'nda ilk etap açılıyor. Asfaltlama sonrası Akansu tarafı pazartesi günü trafiğe açılacak. "
            "Düzenlemeyle bölge trafiğinin rahatlaması hedefleniyor."}
print("[deneme] soru:", __import__("kayseri.kar_ekrani").kar_ekrani.soru(k))
if not os.path.exists("_kayseri/kayseri.mp4"):
    print("[deneme] bugünkü gerçek haberin kartı çiziliyor")
    kar_ekrani.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
