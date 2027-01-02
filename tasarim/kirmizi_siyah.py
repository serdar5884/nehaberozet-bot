"""Kayseri ortak Reels'i için üç kırmızı-siyah (beyaz yazılı) tasarım ÖRNEĞİ. Paylaşım yapmaz.

Kurallar canlıdaki gibi; yardımcılar kirmizi_beyaz.py'den, ses ve video canlıdaki kar_ekrani.uret ile.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from kayseri import kar_ekrani as K, kart
from kirmizi_beyaz import (ALT, ANTON, BEBAS, RUBIK, F, H, HABER, W, _d, bilgi, bol, bos, logo, madde, olcekli, satirlar_yaz, sig,
                           soru_satirlari, yumusak, zipla)

BEYAZ, AL, KOYU, SIYAH, GRI = (255, 255, 255), (226, 16, 32), (120, 0, 12), (11, 10, 13), (170, 168, 176)


def egik(d, x0, y0, x1, y1, renk, e=70):
    d.polygon([(x0 + e, y0), (x1 + e, y0), (x1 - e, y1), (x0 - e, y1)], fill=renk)


# ================================================================ 1) KIRMIZI KESİK (Rubik): siyah zemin, eğik kırmızı bloklar
def k_taban(t):
    img = Image.new("RGB", (W, H), SIYAH)
    d = ImageDraw.Draw(img)
    egik(d, -200, 0, 620, 170, AL)
    egik(d, 660, 0, 760, 170, BEYAZ)
    egik(d, 460, 1680, 1300, H, AL)
    egik(d, 320, 1680, 420, H, BEYAZ)
    return img


def k_imza(img):
    ImageDraw.Draw(img).text((540, 1610), kart.SAYFA, font=F(RUBIK, 40), fill=BEYAZ, anchor="mm")


def k_manset(k, etiket, p, t):
    img = k_taban(t)
    logo(img, 540, 330, 180)
    yer, a, b, _ = bilgi(k)
    d = ImageDraw.Draw(img)
    d.text((540, 490), etiket, font=F(RUBIK, 52), fill=AL, anchor="mm")
    f = sig(yer, RUBIK, 960, 230)
    d.text((540, 650), yer, font=f, fill=BEYAZ, anchor="mm")
    L, f1 = bol(a, RUBIK, 880, 190, 2)
    y = 830
    for i, s in enumerate(L):
        q = yumusak((p - .08 - i * .1) * 5)
        x = (1 - q) * (-1200 if i % 2 == 0 else 1200)
        h = f1.size * 1.22
        egik(d, x - 40, y, x + 1120, y + h, AL, 40)
        d.text((540 + x, y + h * .52), s, font=f1, fill=BEYAZ, anchor="mm")
        y += h + 20
    L2, f2 = bol(b, RUBIK, 880, 96, 2)
    yuk = len(L2) * f2.size * 1.14
    q = yumusak((p - .35) * 5)
    egik(d, 90, y + 24 + (1 - q) * 900, 990, y + 24 + yuk + 44 + (1 - q) * 900, BEYAZ, 30)
    satirlar_yaz(d, L2, f2, y + 46 + (1 - q) * 900, SIYAH)
    k_imza(img)
    return img


def k_bilgiler(k, adim, p, t):
    img = k_taban(t)
    logo(img, 540, 310, 150)
    yer, _, _, tarih = bilgi(k)
    d = ImageDraw.Draw(img)
    egik(d, 110, 430, 970, 540, AL, 34)
    bas = f"{yer}  |  {tarih}"
    d.text((540, 486), bas, font=sig(bas, RUBIK, 780, 50), fill=BEYAZ, anchor="mm")
    y = 600
    for i, m in enumerate(k["maddeler"][:adim]):
        q = 1 if i < adim - 1 else yumusak(p)
        x = (1 - q) * 1200
        L, f = bol(madde(m), RUBIK, 800, 66, 3)
        yuk = max(220, len(L) * f.size * 1.18 + 70)
        d.rectangle([80 + x, y, 100 + x, y + yuk], fill=AL)
        d.text((140 + x, y + 10), f"0{i + 1}", font=F(RUBIK, 46), fill=AL, anchor="la")
        satirlar_yaz(d, L, f, y + 76, BEYAZ, x=140 + x, anchor="lm", aralik=1.18)
        y += yuk + 70
    k_imza(img)
    return img


def k_kapanis(k, p, t):
    img = k_taban(t)
    satirlar, cagri = soru_satirlari(k)
    logo(img, 540, 380, 220)
    d = ImageDraw.Draw(img)
    q = yumusak(p * 4)
    egik(d, -260, 590, -260 + 1640 * q, 1110, AL, 90)
    f = min((sig(x, RUBIK, 900, 130) for x in satirlar), key=lambda z: z.size)
    if p > .18:
        for i, s in enumerate(satirlar):
            d.text((540, 750 + i * 200), s, font=f, fill=BEYAZ, anchor="mm")
    d.rectangle([180, 1190, 900, 1320], fill=BEYAZ)
    d.text((540, 1256), cagri, font=sig(cagri, RUBIK, 660, 70), fill=AL, anchor="mm")
    d.text((540, 1430), kart.BIZ_LINK, font=F(ALT, 40), fill=GRI, anchor="mm")
    k_imza(img)
    return img


# ================================================================ 2) SİREN IŞIĞI (Anton): siyah zemin, yanıp sönen kırmızı ışık halkaları
@lru_cache(maxsize=40)
def isima(adim, cy):
    g = Image.new("L", (W // 4, H // 4), 0)
    d = ImageDraw.Draw(g)
    guc = .55 + .45 * math.sin(adim / 20 * math.tau)
    r = 150
    d.ellipse([W / 8 - r, cy / 4 - r, W / 8 + r, cy / 4 + r], fill=int(190 * guc))
    return g.filter(ImageFilter.GaussianBlur(52)).resize((W, H), Image.BILINEAR)


def s_taban(t, cy=800):
    img = Image.new("RGB", (W, H), SIYAH)
    img.paste(KOYU, (0, 0), isima(int(t * 20) % 20, cy))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(4):
        r = (t * 260 + i * 260) % 1040 + 80
        d.ellipse([540 - r, cy - r, 540 + r, cy + r], outline=(226, 16, 32, int(170 * (1 - r / 1120))), width=7)
    d.rounded_rectangle([34, 34, W - 34, H - 34], 46, outline=AL + (255,), width=12)
    return img


def s_imza(img):
    ImageDraw.Draw(img).text((540, 1590), kart.SAYFA, font=F(ANTON, 46), fill=BEYAZ, anchor="mm")


def s_manset(k, etiket, p, t):
    img = s_taban(t, 760)
    logo(img, 540, 310, 180)
    yer, a, b, _ = bilgi(k)
    d = ImageDraw.Draw(img)
    w = _d.textlength(etiket, font=F(ANTON, 60)) + 90
    d.rounded_rectangle([540 - w / 2, 450, 540 + w / 2, 546], 48, fill=AL)
    d.text((540, 498), etiket, font=F(ANTON, 60), fill=BEYAZ, anchor="mm")
    kat = bos()
    ImageDraw.Draw(kat).text((540, 740), yer, font=sig(yer, ANTON, 920, 340), fill=BEYAZ, anchor="mm", stroke_width=8, stroke_fill=AL)
    olcekli(img, kat, 1.35 - .35 * yumusak(p * 5), 540, 740)
    d = ImageDraw.Draw(img)
    if p > .18:
        L, f1 = bol(a, ANTON, 900, 200, 2)
        y = satirlar_yaz(d, L, f1, 925, AL, stroke_width=6, stroke_fill=BEYAZ, aralik=1.2)
        if p > .35:
            d.line([(300, y + 34), (780, y + 34)], fill=AL, width=8)
            L2, f2 = bol(b, ANTON, 900, 100, 2)
            satirlar_yaz(d, L2, f2, y + 62, BEYAZ, aralik=1.18)
    s_imza(img)
    return img


def s_bilgiler(k, adim, p, t):
    img = s_taban(t, 900)
    logo(img, 540, 300, 150)
    yer, _, _, tarih = bilgi(k)
    d = ImageDraw.Draw(img)
    d.text((540, 450), yer, font=sig(yer, ANTON, 900, 110), fill=BEYAZ, anchor="mm")
    d.text((540, 548), tarih, font=F(ANTON, 48), fill=AL, anchor="mm")
    y = 620
    for i, m in enumerate(k["maddeler"][:adim]):
        q = 1 if i < adim - 1 else zipla(p)
        L, f = bol(madde(m), ANTON, 820, 78, 3)
        yuk = len(L) * f.size * 1.2 + 70
        kat = bos()
        c = ImageDraw.Draw(kat)
        c.rounded_rectangle([90, y, 990, y + yuk], 34, fill=(18, 14, 18, 235), outline=AL, width=7)
        c.ellipse([504, y - 30, 576, y + 42], fill=AL)
        c.text((540, y + 6), str(i + 1), font=F(ANTON, 46), fill=BEYAZ, anchor="mm")
        satirlar_yaz(c, L, f, y + 46, BEYAZ, aralik=1.2)
        olcekli(img, kat, .6 + .4 * q, 540, y + yuk / 2)
        y += yuk + 56
    s_imza(img)
    return img


def s_kapanis(k, p, t):
    img = s_taban(t, 820)
    satirlar, cagri = soru_satirlari(k)
    logo(img, 540, 340, 200)
    kat = bos()
    c = ImageDraw.Draw(kat)
    f = min((sig(x, ANTON, 880, 180) for x in satirlar), key=lambda z: z.size)
    c.text((540, 720), satirlar[0], font=f, fill=BEYAZ, anchor="mm")
    c.text((540, 720 + f.size * 1.25), satirlar[1], font=f, fill=AL, anchor="mm", stroke_width=6, stroke_fill=BEYAZ)
    olcekli(img, kat, .7 + .3 * zipla(p * 3), 540, 830)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([230, 1190, 850, 1330], 70, fill=AL)
    d.text((540, 1262), cagri, font=sig(cagri, ANTON, 560, 80), fill=BEYAZ, anchor="mm")
    d.text((540, 1450), kart.BIZ_LINK, font=F(ALT, 40), fill=GRI, anchor="mm")
    s_imza(img)
    return img


# ================================================================ 3) ŞERİT BANDI (Bebas): çapraz kayan kırmızı bantlar, beyaz kartlar
def bant(img, cy, aci, t, yazi_, renk, zemin, hiz):
    uz = 1800
    g = Image.new("RGBA", (uz, 120), zemin + (255,))
    d = ImageDraw.Draw(g)
    f = F(BEBAS, 78)
    adim = _d.textlength(yazi_ + "   •   ", font=f)
    x = -((t * hiz) % adim)
    while x < uz:
        d.text((x, 64), yazi_ + "   •   ", font=f, fill=renk, anchor="lm")
        x += adim
    g = g.rotate(aci, expand=True, resample=Image.BICUBIC)
    img.paste(g, (540 - g.width // 2, int(cy - g.height / 2)), g)


def d_taban(t, ust=True, alt=True):
    img = Image.new("RGB", (W, H), SIYAH)
    d = ImageDraw.Draw(img, "RGBA")
    r = random.Random(5)
    for _ in range(46):                                   # ince çapraz çizgiler
        x, y = r.uniform(-200, W), r.uniform(0, H)
        d.line([(x, y), (x + 320, y - 90)], fill=(226, 16, 32, 55), width=4)
    if ust:
        bant(img, 150, 5, t, "KAYSERİ GÜNCEL HABER", BEYAZ, AL, 220)
    if alt:
        bant(img, 1740, -5, t, "KAYSERİ GÜNCEL HABER", AL, BEYAZ, -220)
    return img


def d_imza(img):
    ImageDraw.Draw(img).text((540, 1600), kart.SAYFA, font=F(BEBAS, 56), fill=BEYAZ, anchor="mm")


def d_manset(k, etiket, p, t):
    img = d_taban(t)
    logo(img, 540, 350, 180)
    yer, a, b, _ = bilgi(k)
    d = ImageDraw.Draw(img)
    q = yumusak(p * 4)
    d.rectangle([540 - 490 * q, 490, 540 + 490 * q, 830], fill=AL)
    d.text((540, 675), yer, font=sig(yer, BEBAS, 930, 370), fill=BEYAZ, anchor="mm")
    L, f1 = bol(a, BEBAS, 940, 260, 2)
    y = satirlar_yaz(d, L, f1, 880 + (1 - yumusak((p - .1) * 5)) * 900, BEYAZ, aralik=.98)
    if p > .3:
        L2, f2 = bol(b, BEBAS, 860, 120, 2)
        yuk = len(L2) * f2.size * 1.04
        d.rectangle([90, y + 30, 990, y + 62 + yuk], fill=BEYAZ)
        satirlar_yaz(d, L2, f2, y + 46, AL, aralik=1.04)
    d_imza(img)
    return img


def d_bilgiler(k, adim, p, t):
    img = d_taban(t, alt=False)
    logo(img, 540, 330, 150)
    yer, _, _, tarih = bilgi(k)
    d = ImageDraw.Draw(img)
    bas = f"{yer}  •  {tarih}"
    d.rectangle([80, 440, 1000, 556], fill=AL)
    d.text((540, 500), bas, font=sig(bas, BEBAS, 860, 84), fill=BEYAZ, anchor="mm")
    y = 600
    for i, m in enumerate(k["maddeler"][:adim]):
        q = 1 if i < adim - 1 else yumusak(p)
        x = (1 - q) * (-1200 if i % 2 == 0 else 1200)
        L, f = bol(madde(m), BEBAS, 820, 90, 3)
        yuk = len(L) * f.size * 1.06 + 66
        d.rectangle([104 + x, y + 18, 1018 + x, y + yuk + 18], fill=AL)
        d.rectangle([80 + x, y, 994 + x, y + yuk], fill=BEYAZ)
        satirlar_yaz(d, L, f, y + 36, SIYAH, x=540 + x, aralik=1.06)
        y += yuk + 44
    d_imza(img)
    return img


def d_kapanis(k, p, t):
    img = d_taban(t)
    satirlar, cagri = soru_satirlari(k)
    logo(img, 540, 380, 210)
    d = ImageDraw.Draw(img)
    f = min((sig(x, BEBAS, 900, 230) for x in satirlar), key=lambda z: z.size)
    kat = bos()
    c = ImageDraw.Draw(kat)
    c.rectangle([60, 570, 1020, 1120], fill=AL)
    for i, s in enumerate(satirlar):
        c.text((540, 740 + i * f.size * 1.08), s, font=f, fill=BEYAZ, anchor="mm")
    olcekli(img, kat, .7 + .3 * zipla(p * 3), 540, 850)
    d = ImageDraw.Draw(img)
    d.text((540, 1250), cagri, font=sig(cagri, BEBAS, 900, 150), fill=BEYAZ, anchor="mm")
    o = math.sin(t * 7) * 14
    d.polygon([(480, 1340 + o), (600, 1340 + o), (540, 1410 + o)], fill=AL)
    d.text((540, 1485), kart.BIZ_LINK, font=F(ALT, 40), fill=GRI, anchor="mm")
    d_imza(img)
    return img


TASARIMLAR = {1: (k_manset, k_bilgiler, k_kapanis), 2: (s_manset, s_bilgiler, s_kapanis), 3: (d_manset, d_bilgiler, d_kapanis)}


def main():
    for no, (a, b, c) in TASARIMLAR.items():
        K.manset, K.bilgiler, K.kapanis = a, b, c
        K.uret(dict(HABER, fotolar=[]), f"_kayseri/ks{no}.mp4", "KAYSERİ GÜNDEMİ")


if __name__ == "__main__":
    main()
