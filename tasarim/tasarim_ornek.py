"""Kayseri ortak Reels'i için üç yeni tasarım ÖRNEĞİ (paylaşım yapmaz, yalnız video üretir).

Her tasarım: ilk karede dev ilçe adı, bilgiler büyük yazıyla sırayla, sonda yoruma çağıran soru.
"""
import math
import os
import random
import subprocess
import sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(HERE)
W, H, FPS = 1080, 1920, 20
BEYAZ, SIYAH = (255, 255, 255), (10, 10, 12)

# örnek haber: 31 Aralık 10.00 turunda yayınlanan Tomarza kar haberi (İHA)
HABER = {
    "ilce": "TOMARZA", "olay": "YOL KAPANDI", "neden": "KAR VE TİPİ", "tarih": "31 ARALIK 2026",
    "maddeler": [["KAR VE TİPİ", "TOMARZA VE", "ARSLANTAŞ'TA"],
                 ["TUFANBEYLİ", "KARAYOLU", "TRAFİĞE KAPALI"],
                 ["SÜRÜCÜLERE", "UYARI: BU YOLU", "KULLANMAYIN"]],
    "vurgu": [2, 0, 1],                                     # her maddede renkli yazılacak satır
    "soru": ["SİZİN YOLDA", "DURUM NE?"],
    "ses": ["Tomarza'da yol kapandı!",
            "Kar ve tipi, Tomarza ile Arslantaş'ta etkili oldu.",
            "Tufanbeyli karayolu ulaşıma kapatıldı.",
            "Sürücülerden bu güzergahı kullanmamaları istendi.",
            "Sizin yolda durum ne? Yoruma yazın."],
}
SAYFA, LINK = "@kayseri.guncelhaber38", "instagram.com/nehaberozet"


@lru_cache(None)
def F(ad, boy):
    return ImageFont.truetype(os.path.join(HERE, "fontlar", ad + ".ttf"), boy)


_d = ImageDraw.Draw(Image.new("L", (4, 4)))


@lru_cache(None)
def sig(t, ad, en, boy):
    while boy > 24 and _d.textlength(t, font=F(ad, boy)) > en:
        boy -= 2
    return F(ad, boy)


def yaz(d, xy, t, f, renk, anchor="mm", **kw):
    d.text(xy, t, font=f, fill=renk, anchor=anchor, **kw)


def yumusak(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def zipla(x):
    """Hafif taşıp yerine oturan giriş."""
    x = max(0.0, min(1.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def olcekli(taban, katman, olcek, cx, cy):
    """RGBA katmanı (cx, cy) merkezli ölçekleyip tabana koyar."""
    if abs(olcek - 1) > .005:
        k = katman.resize((max(1, int(W * olcek)), max(1, int(H * olcek))), Image.BILINEAR)
        x, y = int(cx - cx * olcek), int(cy - cy * olcek)
    else:
        k, x, y = katman, 0, 0
    taban.paste(k, (x, y), k)


def bos():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


@lru_cache(None)
def logo(boy):
    return Image.open(os.path.join(KOK, "kayseri", "logo.png")).convert("RGBA").resize((boy, boy), Image.LANCZOS)


def logo_koy(img, cx, cy, boy):
    img.paste(logo(boy), (cx - boy // 2, cy - boy // 2), logo(boy))


def kar(img, t, adet, renk=(255, 255, 255), guc=200):
    r = random.Random(38)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(adet):
        x, y, b, hiz = r.uniform(0, W), r.uniform(0, H), r.uniform(3, 11), r.uniform(90, 300)
        yy = (y + t * hiz) % H
        xx = (x + math.sin(t * 1.3 + y) * 26 + t * hiz * .28) % W
        d.ellipse([xx, yy, xx + b, yy + b], fill=renk + (int(guc * (b / 11)),))


# ---------------------------------------------------------------- 1) SARI ALARM (Anton)
SARI, KIRMIZI = (255, 212, 0), (230, 20, 30)


def seritler(d, y, h, kay):
    d.rectangle([0, y, W, y + h], fill=SARI)
    for i in range(-2, 16):
        x = i * 96 + kay % 96
        d.polygon([(x, y), (x + 48, y), (x + 48 - h, y + h), (x - h, y + h)], fill=SIYAH)


def t1(sahne, p, t):
    img = Image.new("RGB", (W, H), SIYAH)
    d = ImageDraw.Draw(img)
    seritler(d, 150, 62, t * 120)
    seritler(d, 1660, 62, -t * 120)
    k = bos()
    c = ImageDraw.Draw(k)
    if sahne == 0:
        f = sig(HABER["ilce"], "anton-400", 1010, 470)
        yaz(c, (540, 700), HABER["ilce"], f, BEYAZ)
        q = (p - .35) * 4
        if q > 0:
            g = bos()
            e = ImageDraw.Draw(g)
            e.rectangle([60, 930, 1020, 1200], fill=SARI)
            yaz(e, (540, 1062), HABER["olay"], sig(HABER["olay"], "anton-400", 900, 230), SIYAH)
            olcekli(k, g, 2.0 - yumusak(q), 540, 1065) if q < 1 else k.paste(g, (0, 0), g)
        if p > .6:
            yaz(c, (540, 1330), HABER["neden"], F("anton-400", 120), KIRMIZI)
        olcekli(img, k, 1.0 + .06 * p, 540, 850)
    elif sahne <= 3:
        m, v = HABER["maddeler"][sahne - 1], HABER["vurgu"][sahne - 1]
        yaz(c, (80, 420), f"{sahne}/3", F("anton-400", 190), SARI, "lm")
        yaz(c, (1000, 390), HABER["ilce"], F("anton-400", 84), BEYAZ, "rm")
        yaz(c, (1000, 476), HABER["tarih"], F("anton-400", 44), (150, 150, 155), "rm")
        for i, s in enumerate(m):
            q = yumusak((p - i * .1) * 5)
            f = sig(s, "anton-400", 920, 250)
            y = 760 + i * 270
            x = 80 - (1 - q) * 1100
            if i == v:
                w = _d.textlength(s, font=f)
                c.rectangle([x - 24, y - f.size * .64, x + w + 24, y + f.size * .68], fill=SARI)
                yaz(c, (x, y), s, f, SIYAH, "lm")
            else:
                yaz(c, (x, y), s, f, BEYAZ, "lm")
        img.paste(k, (0, 0), k)
    else:
        c.rectangle([0, 520, W, 1150], fill=SARI)
        for i, s in enumerate(HABER["soru"]):
            yaz(c, (540, 700 + i * 260), s, sig(s, "anton-400", 960, 250), SIYAH)
        olcekli(img, k, .7 + .3 * zipla(p * 3), 540, 835)
        d = ImageDraw.Draw(img)
        yaz(d, (540, 1270), "YORUMA YAZ", F("anton-400", 120), BEYAZ)
        o = math.sin(t * 7) * 14
        d.polygon([(470, 1370 + o), (610, 1370 + o), (540, 1440 + o)], fill=KIRMIZI)
        yaz(d, (540, 1540), LINK, F("anton-400", 44), (150, 150, 155))
    logo_koy(img, 930 if sahne else 540, 1550 if 0 < sahne <= 3 else 340, 150) if sahne <= 3 else logo_koy(img, 540, 350, 210)
    ImageDraw.Draw(img).text((90 if 0 < sahne <= 3 else 540, 1590), SAYFA, font=F("anton-400", 42), fill=BEYAZ, anchor="lm" if 0 < sahne <= 3 else "mm")
    return img


# ---------------------------------------------------------------- 2) KAR EKRANI (Montserrat)
LACI, BUZ, AL = (14, 30, 64), (214, 233, 250), (224, 28, 44)
M9, M7 = "montserrat-900", "montserrat-700"


@lru_cache(None)
def buz_zemin():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        o = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * o) for a, b in zip((120, 170, 225), BUZ)))
    d.polygon([(0, 1700), (260, 1500), (430, 1560), (620, 1330), (720, 1420), (790, 1390), (1080, 1640), (1080, H), (0, H)], fill=(96, 128, 172))
    d.polygon([(620, 1330), (720, 1420), (790, 1390), (900, 1485), (800, 1465), (735, 1510), (660, 1440), (560, 1405)], fill=(245, 250, 255))
    d.polygon([(0, 1780), (330, 1640), (700, 1760), (1080, 1660), (1080, H), (0, H)], fill=(240, 247, 255))
    return img


def kart_ciz(c, y, satirlar, v, kayma):
    x = 70 + kayma
    c.rounded_rectangle([x, y + 12, x + 940, y + 264], 44, fill=(20, 40, 80, 60))
    c.rounded_rectangle([x, y, x + 940, y + 252], 44, fill=(255, 255, 255, 245))
    c.rounded_rectangle([x, y, x + 26, y + 252], 13, fill=AL)
    for i, s in enumerate(satirlar):
        yaz(c, (x + 70, y + 52 + i * 74), s, sig(s, M9, 830, 66), AL if i == v else LACI, "lm")


def t2(sahne, p, t):
    img = buz_zemin().copy()
    kar(img, t, 170, guc=235)                              # kar yazıların arkasında kalır
    d = ImageDraw.Draw(img, "RGBA")
    k = bos()
    c = ImageDraw.Draw(k)
    logo_koy(img, 540, 330, 170)
    if sahne == 0:
        c.rounded_rectangle([200, 520, 880, 640], 60, fill=AL)
        yaz(c, (540, 580), "SON DAKİKA", F(M9, 64), BEYAZ)
        yaz(c, (540, 820), HABER["ilce"], sig(HABER["ilce"], M9, 980, 220), LACI)
        a, b = HABER["olay"].split()
        yaz(c, (540, 1030), a, sig(a, M9, 940, 210), AL)
        yaz(c, (540, 1240), b, sig(b, M9, 940, 190), AL)
        olcekli(img, k, .8 + .2 * zipla(p * 4), 540, 950)
    elif sahne <= 3:
        d.rounded_rectangle([70, 465, 1010, 585], 60, fill=LACI + (255,))
        yaz(d, (540, 526), f"{HABER['ilce']}  |  {HABER['neden']}", sig(f"{HABER['ilce']}  |  {HABER['neden']}", M9, 860, 52), BEYAZ)
        for i in range(sahne):
            q = 1 if i < sahne - 1 else zipla(p * 3.5)
            kart_ciz(c, 630 + i * 280, HABER["maddeler"][i], HABER["vurgu"][i], int((1 - q) * 1100))
        img.paste(k, (0, 0), k)
    else:
        c.rounded_rectangle([70, 560, 1010, 1060], 70, fill=LACI)
        c.polygon([(220, 1050), (360, 1050), (200, 1170)], fill=LACI)
        for i, s in enumerate(HABER["soru"]):
            yaz(c, (540, 720 + i * 180), s, sig(s, M9, 840, 120), BEYAZ)
        olcekli(img, k, .7 + .3 * zipla(p * 3), 540, 830)
        d = ImageDraw.Draw(img, "RGBA")
        if p > .3:
            d.rounded_rectangle([300, 1190, 1010, 1340], 70, fill=AL)
            yaz(d, (655, 1266), "YORUMA YAZ", F(M9, 66), BEYAZ)
        yaz(d, (540, 1430), LINK, F(M7, 40), LACI)
    d = ImageDraw.Draw(img, "RGBA")
    w = _d.textlength(SAYFA, font=F(M7, 38))
    d.rounded_rectangle([540 - w / 2 - 30, 1515, 540 + w / 2 + 30, 1583], 34, fill=(255, 255, 255, 230))
    yaz(d, (540, 1549), SAYFA, F(M7, 38), LACI)
    return img


# ---------------------------------------------------------------- 3) DEV MANŞET (Bebas Neue)
KIZIL, KOYU, KREM = (206, 10, 26), (120, 0, 14), (250, 244, 232)
BB = "bebas-neue-400"


@lru_cache(None)
def kizil_zemin():
    img = Image.new("RGB", (W, H), KIZIL)
    d = ImageDraw.Draw(img)
    for i in range(-8, 26):
        d.polygon([(i * 130, 0), (i * 130 + 55, 0), (i * 130 - 500, H), (i * 130 - 555, H)], fill=(190, 6, 22))
    return img


def bant(k, cy, t, zemin_, renk, boy, aci):
    g = bos()
    c = ImageDraw.Draw(g)
    f = sig(t, BB, 940, boy)
    h = f.size * .98
    c.rectangle([-80, cy - h / 2, W + 80, cy + h / 2], fill=zemin_)
    yaz(c, (540, cy + f.size * .03), t, f, renk)
    g = g.rotate(aci, resample=Image.BICUBIC, center=(540, cy))
    k.alpha_composite(g)
    return k


def t3(sahne, p, t):
    img = kizil_zemin().copy()
    d = ImageDraw.Draw(img)
    d.rectangle([0, 160, W, 250], fill=SIYAH)
    kay = int(t * 190) % 620
    for i in range(-1, 4):
        yaz(d, (i * 620 - kay + 310, 208), "KAYSERİ SON DAKİKA  •", F(BB, 62), KREM)
    if sahne == 0:
        k = bos()
        yaz(ImageDraw.Draw(k), (540, 640), HABER["ilce"], sig(HABER["ilce"], BB, 1000, 520), KREM,
            stroke_width=6, stroke_fill=KOYU)
        olcekli(img, k, 1.5 - .5 * yumusak(p * 4), 540, 640)
        a, b = HABER["olay"].split()
        if p > .25:
            k = bant(bos(), 1010, a, KREM, SIYAH, 330, 4)
            img.paste(k, (int((1 - yumusak((p - .25) * 5)) * -1100), 0), k)
        if p > .45:
            k = bant(bos(), 1290, b, SIYAH, KREM, 300, -3)
            img.paste(k, (int((1 - yumusak((p - .45) * 5)) * 1100), 0), k)
    elif sahne <= 3:
        m, v = HABER["maddeler"][sahne - 1], HABER["vurgu"][sahne - 1]
        yaz(d, (540, 470), f"{HABER['ilce']}  •  {HABER['tarih']}", F(BB, 66), KREM)
        stil = [(KREM, SIYAH, 3), (SIYAH, KREM, -2), (KREM, KIZIL, 2)]
        for i, s in enumerate(m):
            q = yumusak((p - i * .12) * 5)
            if q <= 0:
                continue
            zemin_, renk, aci = stil[i]
            if i == v:
                zemin_, renk = (255, 206, 0), SIYAH
            k = bant(bos(), 700 + i * 300, s, zemin_, renk, 270, aci)
            img.paste(k, (int((1 - q) * (1100 if i % 2 else -1100)), 0), k)
    else:
        k = bos()
        c = ImageDraw.Draw(k)
        yaz(c, (540, 700), "?", F(BB, 420), (255, 206, 0), stroke_width=8, stroke_fill=KOYU)
        for i, s in enumerate(HABER["soru"]):
            yaz(c, (540, 990 + i * 210), s, sig(s, BB, 980, 240), KREM, stroke_width=5, stroke_fill=KOYU)
        olcekli(img, k, .7 + .3 * zipla(p * 3), 540, 900)
        d = ImageDraw.Draw(img)
        d.rectangle([180, 1330, 900, 1450], fill=SIYAH)
        yaz(d, (540, 1393), "YORUMA YAZ", F(BB, 100), KREM)
        yaz(d, (540, 1610), LINK, F(BB, 50), KREM)
    d = ImageDraw.Draw(img)
    logo_koy(img, 540, 345 if sahne != 4 else 350, 150)
    yaz(d, (540, 1540), SAYFA, F(BB, 54), KREM)
    return img


TASARIMLAR = {1: t1, 2: t2, 3: t3}


def sureler(sesler):
    en_az = [2.4, 3.2, 3.0, 3.2, 3.4]
    return [max(a, (sesler[i][1] + .35) if sesler else a) for i, a in enumerate(en_az)]


def uret(no, out, sesler, ffmpeg, muzik, filtre_son):
    ciz, sn = TASARIMLAR[no], sureler(sesler)
    toplam = sum(sn)
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"] + muzik
    if sesler:
        bas, fc, adlar = 0.0, "[1:a]volume=0.16,aformat=channel_layouts=stereo[m];", "[m]"
        for i, (yol, _) in enumerate(sesler):
            cmd += ["-i", yol]
            ms = int((bas + .12) * 1000)
            fc += f"[{i + 2}:a]aformat=channel_layouts=stereo,volume=1.6,adelay={ms}|{ms}[s{i}];"
            adlar += f"[s{i}]"
            bas += sn[i]
        fc += f"{adlar}amix=inputs={len(sesler) + 1}:normalize=0:duration=first,{filtre_son}[a]"
    else:
        fc = f"[1:a]{filtre_son}[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v:0", "-map", "[a]", "-t", f"{toplam:.2f}", "-r", "30", "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t, sahne, bas = 0.0, 0, 0.0
    for i in range(int(toplam * FPS)):
        t = i / FPS
        while sahne < 4 and t >= bas + sn[sahne]:
            bas += sn[sahne]
            sahne += 1
        p.stdin.write(ciz(sahne, (t - bas) / sn[sahne], t).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("video birleştirilemedi")
    print(f"[tasarim] {no}: {toplam:.1f} sn, {os.path.getsize(out) // 1024} KB, ses {'var' if sesler else 'yok'}")


def kare(no, sahne, p=.9, t=1.7):
    return TASARIMLAR[no](sahne, p, t)


if __name__ == "__main__":
    # GitHub'da: sesli ve müzikli; kendi bot yardımcılarımızla
    sys.path.insert(0, KOK)
    import bot
    sesler = bot.seslendir(HABER["ses"])
    os.makedirs("_kayseri", exist_ok=True)
    for no in TASARIMLAR:
        muzik, filtre = bot._ses(sum(sureler(sesler)))
        uret(no, f"_kayseri/tasarim{no}.mp4", sesler, bot._ffmpeg(), muzik, filtre)
