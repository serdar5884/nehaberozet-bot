"""Yedek yolu sınar (paylaşmaz): yeni tasarımın her adımı bozulunca gönderi yine hazırlanıyor mu?"""
import os, bot
bot._photo_for = lambda m, i: (None, None, None)
def patla(*a, **k): raise RuntimeError("deneme hatası")
R = lambda: {"kanca": "Deneme", "maddeler": ["Deneme haberi yapıldı."] * 2, "kartlar": [{"kategori": "Gündem", "baslik": f"Deneme haberi {i} yapıldı"} for i in range(2)]}
def dene(ad):
    for f in ("_reel.mp4", "_story.jpg"):
        if os.path.exists(f): os.remove(f)
    ig = bot.instagram_flash(R(), []); ok = bot.instagram_post(ig)
    print(f"YEDEK {ad}: ok={ok} reel={os.path.exists('_reel.mp4')} story={os.path.exists('_story.jpg')} slayt={len(ig[0])} yeni={bool(bot.FLAS)}")
v = bot.flas_video; u, k = v.uret, v.kartlar
dene("normal")
v.uret = patla; dene("video bozuk"); v.uret = u
v.kartlar = patla; dene("kart bozuk"); v.kartlar = k
bot.flas_video = None; dene("modül yok")
