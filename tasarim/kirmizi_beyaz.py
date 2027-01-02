"""Kayseri ortak Reels'i için üç kırmızı-beyaz tasarım ÖRNEĞİ (paylaşım yapmaz).

Canlıdaki kurallar aynen: ilk karede büyük ilçe adı, konuya göre yorum sorusu (ağır haberde yok), yalnız bizim link.
Her tasarım üç sahne verir: manset, bilgiler, kapanis. Ses, süre ve video canlıdaki kar_ekrani.uret ile yapılır.
"""
import datetime
import math
import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from kayseri import kar_ekrani as K, kart

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
BEYAZ, AL, KOYU, SIYAH, KREM = (255, 255, 255), (214, 12, 28), (128, 0, 14), (16, 14, 18), (255, 243, 240)
ANTON, BEBAS, RUBIK, ALT = "anton-400", "bebas-neue-400", "rubik-900", "montserrat-700"


@lru_cache(None)
def F(ad, boy):
    return ImageFont.truetype(os.path.join(HERE, "fontlar", ad + ".ttf"), boy)


_d = ImageDraw.Draw(Image.new("L", (4, 4)))


def sig(t, ad, en, boy):
    while boy > 24 and _d.textlength(t, font=F(ad, boy)) > en:
        boy -= 2
    return F(ad, boy)


def bol(t, ad, en, boy, satir):
    """En çok `satir` satıra dengeli böler, en büyük okunan boyu seçer."""
    k, en_iyi = t.split(), None
    for n in range(1, min(satir, len(k)) + 1):
        if n == 1:
            bolmeler = [[" ".join(k)]]
        elif n == 2:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:])] for i in range(1, len(k))]
        else:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:j]), " ".join(k[j:])] for i in range(1, len(k)) for j in range(i + 1, len(k))]
        L = min(bolmeler, key=lambda b: max(_d.textlength(x, font=F(ad, 100)) for x in b))
        s = boy
        while s > 30 and max(_d.textlength(x, font=F(ad, s)) for x in L) > en:
            s -= 2
        if en_iyi is None or s > en_iyi[1] * 1.15:
            en_iyi = (L, s)
    return en_iyi[0], F(ad, en_iyi[1])


def satirlar_yaz(d, L, f, y, renk, x=540, anchor="mm", aralik=1.14, **kw):
    for s in L:
        d.text((x, y + f.size * .56), s, font=f, fill=renk, anchor=anchor, **kw)
        y += f.size * aralik
    return y


def yumusak(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def zipla(x):
    x = max(0.0, min(1.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def bos():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def olcekli(taban, kat, olcek, cx, cy):
    K.olcekli(taban, kat, olcek, cx, cy)


def madde(m):
    return K.BUYUK(" ".join(str(m.get(a) or "") for a in ("ust", "vurgu", "alt") if m.get(a)))


def bilgi(k):
    yer = K.ilce(k)
    a, b = K._olay(k, yer)
    return K.BUYUK(yer), K.BUYUK(a), K.BUYUK(b), f"{k['tarih'].day} {kart.AYLAR[k['tarih'].month - 1]} {k['tarih'].year}"


def logo(img, cx, cy, boy, halka=True):
    if halka:
        ImageDraw.Draw(img).ellipse([cx - boy / 2 - 10, cy - boy / 2 - 10, cx + boy / 2 + 10, cy + boy / 2 + 10], fill=BEYAZ)
    img.paste(kart.logo(boy), (int(cx - boy / 2), int(cy - boy / 2)), kart.logo(boy))


def soru_satirlari(k):
    s = K.soru(k)
    return (s or ["GELİŞMELER İÇİN", "TAKİPTE KALIN"]), ("YORUMA YAZ" if s else "DETAY AÇIKLAMADA")


# ================================================================ 1) BEYAZ MANŞET (Rubik): beyaz zemin, kırmızı dev yazı
def b_taban():
    img = Image.new("RGB", (W, H), BEYAZ)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 190], fill=AL)
    d.rectangle([0, 1700, W, H], fill=AL)
    return img


def b_ust(img, yazi_, t):
    d = ImageDraw.Draw(img)
    kay = int(t * 160) % 540
    for i in range(-1, 4):
        d.text((i * 540 - kay + 270, 110), yazi_ + "  •", font=F(RUBIK, 46), fill=BEYAZ, anchor="mm")
    logo(img, 540, 330, 170, halka=False)
    d.text((540, 1600), kart.SAYFA, font=F(RUBIK, 40), fill=SIYAH, anchor="mm")


def b_manset(k, etiket, p, t):
    img = b_taban()
    b_ust(img, etiket, t)
    yer, a, b, _ = bilgi(k)
    kat = bos()
    c = ImageDraw.Draw(kat)
    f = sig(yer, RUBIK, 960, 240)
    c.text((540, 590), yer, font=f, fill=AL, anchor="mm")
    c.rectangle([90, 590 + f.size * .56, 990, 590 + f.size * .56 + 18], fill=SIYAH)
    L, f1 = bol(a, RUBIK, 940, 200, 3)
    y = satirlar_yaz(c, L, f1, 760, SIYAH)
    L2, f2 = bol(b, RUBIK, 860, 90, 2)
    y += 44
    yuk = len(L2) * f2.size * 1.14
    c.rectangle([0, y - 24, W, y + yuk + 24], fill=AL)
    satirlar_yaz(c, L2, f2, y, BEYAZ)
    olcekli(img, kat, 1.14 - .14 * yumusak(p * 5), 540, 850)
    return img


def b_bilgiler(k, adim, p, t):
    img = b_taban()
    yer, _, _, tarih = bilgi(k)
    b_ust(img, f"{yer}", t)
    d = ImageDraw.Draw(img)
    d.text((540, 476), tarih, font=F(RUBIK, 46), fill=AL, anchor="mm")
    kat = bos()
    c = ImageDraw.Draw(kat)
    y = 560
    for i, m in enumerate(k["maddeler"][:adim]):
        q = 1 if i < adim - 1 else zipla(p)
        x = int((1 - q) * 1100)
        L, f = bol(madde(m), RUBIK, 700, 70, 3)
        yuk = max(230, len(L) * f.size * 1.18 + 70)
        c.ellipse([80 + x, y + yuk / 2 - 80, 240 + x, y + yuk / 2 + 80], fill=AL)
        c.text((160 + x, y + yuk / 2), str(i + 1), font=F(RUBIK, 100), fill=BEYAZ, anchor="mm")
        satirlar_yaz(c, L, f, y + (yuk - len(L) * f.size * 1.18) / 2, SIYAH, x=290 + x, anchor="lm", aralik=1.18)
        c.rectangle([290 + x, y + yuk + 8, 1000 + x, y + yuk + 16], fill=AL)
        y += yuk + 50
    img.paste(kat, (0, 0), kat)
    return img


def b_kapanis(k, p, t):
    img = Image.new("RGB", (W, H), AL)
    d = ImageDraw.Draw(img)
    satirlar, cagri = soru_satirlari(k)
    logo(img, 540, 380, 220)
    kat = bos()
    c = ImageDraw.Draw(kat)
    c.rectangle([60, 580, 1020, 1120], fill=BEYAZ)
    f = min((sig(x, RUBIK, 880, 130) for x in satirlar), key=lambda z: z.size)
    for i, s in enumerate(satirlar):
        c.text((540, 750 + i * 200), s, font=f, fill=AL, anchor="mm")
    olcekli(img, kat, .7 + .3 * zipla(p * 3), 540, 850)
    d.text((540, 1250), cagri, font=sig(cagri, RUBIK, 900, 90), fill=BEYAZ, anchor="mm")
    o = math.sin(t * 7) * 14
    d.polygon([(470, 1340 + o), (610, 1340 + o), (540, 1420 + o)], fill=BEYAZ)
    d.text((540, 1500), kart.BIZ_LINK, font=F(ALT, 40), fill=KREM, anchor="mm")
    d.text((540, 1600), kart.SAYFA, font=F(RUBIK, 40), fill=BEYAZ, anchor="mm")
    return img


# ================================================================ 2) KIRMIZI PATLAMA (Anton): dönen ışınlar, beyaz etiketler
def p_taban(t, cy=850):
    img = Image.new("RGB", (W, H), AL)
    d = ImageDraw.Draw(img)
    for i in range(18):
        a = math.radians(i * 20 + t * 14)
        b = a + math.radians(9)
        d.polygon([(540, cy), (540 + 1900 * math.cos(a), cy + 1900 * math.sin(a)), (540 + 1900 * math.cos(b), cy + 1900 * math.sin(b))], fill=(232, 30, 44))
    return img


def p_etiket(kat, cy, t, f, zemin, renk, aci, pay=46):
    g = bos()
    c = ImageDraw.Draw(g)
    w, h = _d.textlength(t, font=f) + pay * 2, f.size * 1.3
    c.rounded_rectangle([540 - w / 2 + 14, cy - h / 2 + 16, 540 + w / 2 + 14, cy + h / 2 + 16], 26, fill=(110, 0, 10, 150))
    c.rounded_rectangle([540 - w / 2, cy - h / 2, 540 + w / 2, cy + h / 2], 26, fill=zemin)
    c.text((540, cy), t, font=f, fill=renk, anchor="mm")
    kat.alpha_composite(g.rotate(aci, resample=Image.BICUBIC, center=(540, cy)))


def p_alt(img):
    d = ImageDraw.Draw(img)
    d.text((540, 1585), kart.SAYFA, font=F(ANTON, 46), fill=BEYAZ, anchor="mm")


def p_manset(k, etiket, p, t):
    img = p_taban(t)
    logo(img, 540, 330, 180)
    yer, a, b, _ = bilgi(k)
    kat = bos()
    p_etiket(kat, 520, etiket, F(ANTON, 60), SIYAH, BEYAZ, 0)
    f = sig(yer, ANTON, 950, 330)
    ImageDraw.Draw(kat).text((540, 730), yer, font=f, fill=BEYAZ, anchor="mm", stroke_width=10, stroke_fill=KOYU)
    olcekli(img, kat, .6 + .4 * zipla(p * 4), 540, 730)
    L, f1 = bol(a, ANTON, 860, 165, 2)
    y = 975
    for i, s in enumerate(L):
        if p > .12 + i * .1:
            k2 = bos()
            p_etiket(k2, y, s, f1, BEYAZ, AL, 4 if i % 2 == 0 else -3)
            olcekli(img, k2, 1.6 - .6 * yumusak((p - .12 - i * .1) * 6), 540, y)
        y += f1.size * 1.4
    if p > .4:
        k3 = bos()
        p_etiket(k3, y + 5, b, sig(b, ANTON, 900, 90), SIYAH, BEYAZ, -2)
        img.paste(k3, (0, 0), k3)
    p_alt(img)
    return img


def p_bilgiler(k, adim, p, t):
    img = p_taban(t)
    logo(img, 540, 330, 160)
    yer, _, _, tarih = bilgi(k)
    kat = bos()
    p_etiket(kat, 490, f"{yer}  |  {tarih}", sig(f"{yer}  |  {tarih}", ANTON, 840, 60), SIYAH, BEYAZ, 0)
    img.paste(kat, (0, 0), kat)
    y = 600
    for i, m in enumerate(k["maddeler"][:adim]):
        L, f = bol(madde(m), ANTON, 820, 82, 3)
        yuk = len(L) * f.size * 1.2 + 70
        g = bos()
        c = ImageDraw.Draw(g)
        c.rounded_rectangle([104, y + 16, 1004, y + yuk + 16], 30, fill=(110, 0, 10, 150))
        c.rounded_rectangle([90, y, 990, y + yuk], 30, fill=BEYAZ)
        satirlar_yaz(c, L, f, y + 35, AL if i % 2 == 0 else SIYAH, aralik=1.2)
        g = g.rotate((2.2, -2.2, 1.6)[i], resample=Image.BICUBIC, center=(540, y + yuk / 2))
        q = 1 if i < adim - 1 else yumusak(p)
        olcekli(img, g, 1.5 - .5 * q, 540, y + yuk / 2)
        y += yuk + 36
    p_alt(img)
    return img


def p_kapanis(k, p, t):
    img = p_taban(t, 830)
    satirlar, cagri = soru_satirlari(k)
    logo(img, 540, 350, 200)
    kat = bos()
    f = min((sig(x, ANTON, 840, 160) for x in satirlar), key=lambda z: z.size)
    p_etiket(kat, 700, satirlar[0], f, BEYAZ, AL, 3)
    p_etiket(kat, 700 + f.size * 1.5, satirlar[1], f, SIYAH, BEYAZ, -3)
    olcekli(img, kat, .6 + .4 * zipla(p * 3), 540, 830)
    d = ImageDraw.Draw(img)
    d.text((540, 1220), cagri, font=sig(cagri, ANTON, 900, 120), fill=BEYAZ, anchor="mm", stroke_width=6, stroke_fill=KOYU)
    o = math.sin(t * 7) * 14
    d.polygon([(470, 1320 + o), (610, 1320 + o), (540, 1400 + o)], fill=BEYAZ)
    d.text((540, 1470), kart.BIZ_LINK, font=F(ALT, 40), fill=BEYAZ, anchor="mm")
    p_alt(img)
    return img


# ================================================================ 3) YARI YARIYA (Bebas): üst kırmızı, alt beyaz, kayan bloklar
def y_imza(img, renk):
    ImageDraw.Draw(img).text((540, 1540), kart.SAYFA, font=F(BEBAS, 54), fill=renk, anchor="mm")


def y_manset(k, etiket, p, t):
    img = Image.new("RGB", (W, H), BEYAZ)
    d = ImageDraw.Draw(img)
    sinir = int(900 * yumusak(p * 4) + 60 * (1 - yumusak(p * 4)))
    sinir = max(sinir, 760)
    d.polygon([(0, 0), (W, 0), (W, sinir - 60), (0, sinir + 60)], fill=AL)
    yer, a, b, _ = bilgi(k)
    logo(img, 540, 330, 180)
    d = ImageDraw.Draw(img)
    d.text((540, 500), etiket, font=F(BEBAS, 80), fill=BEYAZ, anchor="mm")
    f = sig(yer, BEBAS, 980, 420)
    d.text((540 - int((1 - yumusak(p * 5)) * 500), 690), yer, font=f, fill=BEYAZ, anchor="mm")
    L, f1 = bol(a, BEBAS, 960, 230, 2)
    x = int((1 - yumusak((p - .1) * 5)) * 900)
    y = satirlar_yaz(d, L, f1, 940, AL, x=540 + x, aralik=.96)
    L2, f2 = bol(b, BEBAS, 900, 110, 2)
    satirlar_yaz(d, L2, f2, y + 40, SIYAH, aralik=.98)
    y_imza(img, AL)
    return img


def y_bilgiler(k, adim, p, t):
    img = Image.new("RGB", (W, H), BEYAZ)
    d = ImageDraw.Draw(img)
    yer, _, _, tarih = bilgi(k)
    d.rectangle([0, 0, W, 520], fill=AL)
    logo(img, 540, 300, 150)
    d = ImageDraw.Draw(img)
    d.text((540, 450), f"{yer}  •  {tarih}", font=sig(f"{yer}  •  {tarih}", BEBAS, 940, 90), fill=BEYAZ, anchor="mm")
    y = 520
    n = min(3, len(k["maddeler"]))
    yuk = 930 // max(n, 1)
    for i, m in enumerate(k["maddeler"][:adim]):
        kirmizi = i % 2 == 1
        q = 1 if i < adim - 1 else yumusak(p)
        x = int((1 - q) * (-1100 if i % 2 == 0 else 1100))
        d.rectangle([x, y, x + W, y + yuk], fill=AL if kirmizi else BEYAZ)
        d.text((x + 110, y + yuk / 2), str(i + 1), font=F(BEBAS, 250), fill=BEYAZ if kirmizi else AL, anchor="mm")
        L, f = bol(madde(m), BEBAS, 760, 100, 3)
        satirlar_yaz(d, L, f, y + (yuk - len(L) * f.size * 1.04) / 2, BEYAZ if kirmizi else SIYAH, x=x + 240, anchor="lm", aralik=1.04)
        if not kirmizi:
            d.rectangle([x, y + yuk - 8, x + W, y + yuk], fill=AL)
        y += yuk
    y_imza(img, AL)
    return img


def y_kapanis(k, p, t):
    img = Image.new("RGB", (W, H), BEYAZ)
    d = ImageDraw.Draw(img)
    satirlar, cagri = soru_satirlari(k)
    q = yumusak(p * 4)
    d.polygon([(0, 0), (W, 0), (W, 1060 * q), (0, 1180 * q)], fill=AL)
    logo(img, 540, 380, 220)
    d = ImageDraw.Draw(img)
    f = min((sig(x, BEBAS, 950, 230) for x in satirlar), key=lambda z: z.size)
    for i, s in enumerate(satirlar):
        d.text((540, 690 + i * f.size * 1.05), s, font=f, fill=BEYAZ, anchor="mm")
    d.text((540, 1280), cagri, font=sig(cagri, BEBAS, 900, 150), fill=AL, anchor="mm")
    d.text((540, 1420), kart.BIZ_LINK, font=F(ALT, 40), fill=SIYAH, anchor="mm")
    y_imza(img, AL)
    return img


TASARIMLAR = {1: (b_manset, b_bilgiler, b_kapanis), 2: (p_manset, p_bilgiler, p_kapanis), 3: (y_manset, y_bilgiler, y_kapanis)}


def m(u, v, a, s="duyuru"):
    return {"simge": s, "ust": u, "vurgu": v, "alt": a}


# örnek haber: Kar ekranı örneğiyle aynı (31 Aralık Tomarza kar haberi), yan yana karşılaştırılsın
HABER = {"tarih": datetime.date(2026, 12, 31), "ust": "Tomarza'da yol kapandı", "vurgu": "Kar ve tipi", "yaprak": ["Ulaşım", "Kapandı"],
         "baslik": "Tomarza-Tufanbeyli karayolu kar ve tipi nedeniyle ulaşıma kapatıldı", "ozet": "Tomarza'nın Arslantaş Mahallesi'nde kar ve tipi etkili oldu.",
         "maddeler": [m("Tomarza ile", "Arslantaş'ta", "kar ve tipi etkili oldu"), m("Tufanbeyli karayolu", "ulaşıma", "kapatıldı"),
                      m("Sürücülerin bu", "güzergahı", "kullanmaması istendi")],
         "ses": "Tomarza'da yol kapandı. Kar ve tipi Tomarza ile Arslantaş'ta etkili oldu. Tufanbeyli karayolu ulaşıma kapatıldı. "
                "Sürücülerin bu güzergahı kullanmaması istendi."}


def main():
    for no, (a, b, c) in TASARIMLAR.items():
        K.manset, K.bilgiler, K.kapanis = a, b, c
        K.uret(dict(HABER, fotolar=[]), f"_kayseri/kb{no}.mp4", "KAYSERİ GÜNDEMİ")


if __name__ == "__main__":
    main()
