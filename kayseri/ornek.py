"""Yalnız deneme dalında: Tomarza haberinin videosunu yeni fotoğraf denetimi ve yeni kaliteyle yeniden üretir. Hiçbir şey paylaşmaz."""
import datetime
import os
import subprocess

import bot
from kayseri import foto, gemini, video

m = lambda s, u, v, a: {"simge": s, "ust": u, "vurgu": v, "alt": a}
k = {"ust": "Tomarza'da yol kapandı", "vurgu": "Kar ve tipi", "yaprak": ["Ulaşım", "kapandı"], "tarih": datetime.date(2026, 12, 31),
     "maddeler": [m("kar", "Tomarza ile", "Arslantaş'ta", "etkili oldu"), m("yol", "Tufanbeyli karayolu", "ulaşıma", "kapatıldı"),
                  m("uyari", "Sürücülerin bu", "güzergahı", "kullanmaması istendi")],
     "ses": "Tomarza'da kar ve tipi etkili oldu. Tufanbeyli karayolu ulaşıma kapatıldı.",
     "baslik": "Tomarza-Tufanbeyli karayolu kar ve tipi nedeniyle ulaşıma kapatıldı",
     "ozet": "Tomarza'da etkili olan kar ve tipi nedeniyle Tomarza-Tufanbeyli karayolu ulaşıma kapatıldı. Sürücülerden bu güzergahı kullanmamaları istendi.",
     "foto": {"kisi": [], "yer": ["Tomarza"], "arama": ["snow road"]}}
olay = {"metinler": [{"baslik": k["baslik"], "metin": k["ozet"]}]}


def dene(ad, adaylar):
    for a in adaylar[:1]:
        print(f"[örnek] {ad}: {'UYGUN' if foto._mevsim_uygun(a['dosya'], k) else 'ELENDİ'}")


# 1) yayındaki yaz fotoğrafı elenmeli, 2) karlı bir fotoğraf geçmeli
r = bot._wget("https://commons.wikimedia.org/w/api.php", params={"action": "query", "pageids": "115180945", "prop": "imageinfo",
              "iiprop": "url|size", "iiurlwidth": 1280, "format": "json"}).json()["query"]["pages"]["115180945"]["imageinfo"][0]
if bot._wiki_download(r, "_yaz.jpg"):
    dene("yayındaki yaz fotoğrafı", [{"dosya": "_yaz.jpg"}])
dene("karlı fotoğraf (Erciyes)", bot.place_photo("Erciyes snow", 990, 1))

k["fotolar"] = foto.bul(k, olay)
print("[örnek] videoya giren fotoğraf sayısı:", len(k["fotolar"]))
yol, kapak = video.uret(k, "_kayseri/ornek.mp4", "KAYSERİ GÜNDEMİ")
subprocess.run([bot._ffmpeg(), "-hide_banner", "-i", yol])
print("[örnek] boyut (bayt):", os.path.getsize(yol), "| gemini:", gemini.KULLANIM)
