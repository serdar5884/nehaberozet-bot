"""Kayseri Güncel Haber 38 ortak Reels'inin tasarımı (1080x1920): kırmızı-siyah son dakika teması.

Sahneler: 1) açılış: SON DAKİKA + tepe lambası   2) haber: beyaz/sarı manşet + tarih yaprağı + simgeli bilgiler (sırayla gelir)
          3) "Detaylar açıklamada" + sayfanın adı.  Fotoğraf kullanılmaz: ajans telifi ve yanlış fotoğraf riski yok.
Önemli yazılar 110-970 x 250-1560 arasında: Instagram'ın düğmeleri ve ızgara kırpması üstüne gelmez.
"""
import math
import os
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
SIYAH, KIRMIZI, KOYU, SARI, BEYAZ, GRI = (8, 8, 11), (222, 14, 28), (120, 4, 14), (255, 196, 0), (255, 255, 255), (178, 180, 188)
AYLAR = "OCAK ŞUBAT MART NİSAN MAYIS HAZİRAN TEMMUZ AĞUSTOS EYLÜL EKİM KASIM ARALIK".split()
GUNLER = "PAZARTESİ SALI ÇARŞAMBA PERŞEMBE CUMA CUMARTESİ PAZAR".split()
SAYFA, BIZ, BIZ_LINK = "@kayseri.guncelhaber38", "@nehaberozet", "instagram.com/nehaberozet"
SIMGE = {'yangin': 983608, 'kaza': 988687, 'araba': 983307, 'polis': 987451, 'operasyon': 987454, 'saglik': 984815, 'ambulans': 983087,
         'yol': 984162, 'kar': 984855, 'elektrik': 983617, 'su': 984460, 'okul': 984180, 'para': 983474, 'insan': 983044, 'insanlar': 985161,
         'yer': 983886, 'saat': 983376, 'bina': 985489, 'spor': 984248, 'uyari': 983078, 'onay': 986654, 'takvim': 986647, 'otobus': 983271,
         'tren': 984364, 'fabrika': 983567, 'insaat': 985186, 'itfaiye': 985259, 'deprem': 985211, 'duyuru': 983270, 'ara': 983881,
         'yagmur': 984470, 'firtina': 984477, 'tarim': 985234, 'muze': 983152, 'ucak': 983069, 'adliye': 983707, 'trafik': 988028,
         'dogalgaz': 989723, 'asagi': 984878}


def ust(t):
    return str(t).replace("i", "İ").replace("ı", "I").upper()


@lru_cache(None)
def yazi(tip, boy):
    ad = {"egik": "BarlowCondensed_900Black_Italic", "kalin": "BarlowCondensed_800ExtraBold", "orta": "BarlowCondensed_700Bold", "simge": "simge"}[tip]
    return ImageFont.truetype(os.path.join(HERE, "fonts", ad + ".ttf"), boy)


_olc = ImageDraw.Draw(Image.new("L", (4, 4)))


def gen(t, f):
    return _olc.textlength(t, font=f)


def sigdir(t, tip, en, boy, alt=30):
    while boy > alt and gen(t, yazi(tip, boy)) > en:
        boy -= 2
    return yazi(tip, boy)


def bol(t, tip, en, boy, satir, alt, yukseklik=9999, aralik=.9):
    """Metni 1..satir satıra dengeli böler, en büyük okunanı seçer: (satırlar, font). İki satır ancak belirgin büyüyorsa."""
    k, en_iyi = t.split(), None
    for n in range(1, min(satir, len(k)) + 1):
        bolmeler = [[" ".join(k)]] if n == 1 else [[" ".join(k[:i]), " ".join(k[i:])] for i in range(1, len(k))]
        L = min(bolmeler, key=lambda b: max(gen(x, yazi(tip, 100)) for x in b))
        s = min(boy, int(yukseklik / n / aralik))
        while s > alt and max(gen(x, yazi(tip, s)) for x in L) > en:
            s -= 2
        if en_iyi is None or s > en_iyi[1] * 1.3:
            en_iyi = (L, s)
    L, s = en_iyi
    while s > 30 and max(gen(x, yazi(tip, s)) for x in L) > en:
        s -= 2
    return L, yazi(tip, s)


def golgeli(img, xy, t, f, renk, anchor="mm", golge=10, kontur=0, kontur_renk=None):
    g = Image.new("L", img.size, 0)
    ImageDraw.Draw(g).text((xy[0] + 4, xy[1] + 7), t, font=f, fill=210, anchor=anchor, stroke_width=kontur)
    img.paste((0, 0, 0), (0, 0), g.filter(ImageFilter.GaussianBlur(golge)))
    ImageDraw.Draw(img).text(xy, t, font=f, fill=renk, anchor=anchor, stroke_width=kontur, stroke_fill=kontur_renk)


def isik(img, cx, cy, r, renk, guc=1.0):
    """Yumuşak ışık (toplamalı)."""
    k = 8
    b = Image.new("L", (W // k, H // k), 0)
    ImageDraw.Draw(b).ellipse([(cx - r) / k, (cy - r) / k, (cx + r) / k, (cy + r) / k], fill=int(255 * guc))
    b = b.filter(ImageFilter.GaussianBlur(r / k / 2.2)).resize((W, H), Image.BICUBIC)
    return ImageChops.add(img, Image.merge("RGB", [b.point(lambda v, c=c: v * c // 255) for c in renk]))


def serit(d, x0, y0, x1, y1, renk, egim=34, yuk=0):
    """Eğik kenarlı şerit; yuk: sağ ucun yukarı kalkması."""
    d.polygon([(x0 + egim, y0), (x1 + egim, y0 - yuk), (x1 - egim, y1 - yuk), (x0 - egim, y1)], fill=renk)


@lru_cache(None)
def zemin(acilis):
    img = Image.new("RGB", (W, H), SIYAH)
    img = isik(img, 540, 620 if acilis else 330, 640 if acilis else 420, (150, 0, 12), .95 if acilis else .8)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(-10, 30):                                  # çapraz ince çizgiler
        d.line([(i * 90, 0), (i * 90 - 560, H)], fill=(255, 255, 255, 7), width=26)
    for y in range(210, 900 if acilis else 520, 20):          # nokta dokusu
        for x in range(20, W, 20):
            a = int(46 * max(0, 1 - math.hypot(x - 90, y - 330) / 520) + 46 * max(0, 1 - math.hypot(x - 1000, y - 330) / 420))
            if a > 3:
                d.ellipse([x, y, x + 5, y + 5], fill=(255, 60, 60, a))
    alt = Image.new("L", (1, H), 0)
    for y in range(H):
        alt.putpixel((0, y), int(255 * min(1, max(0, (y - 1560) / 300)) * .85))
    img.paste((5, 5, 8), (0, 0), alt.resize((W, H)))
    return img


@lru_cache(None)
def logo(boy):
    L = Image.open(os.path.join(HERE, "logo.png")).convert("RGBA")
    return L.resize((boy, boy), Image.LANCZOS)


def logo_koy(img, cx, cy, boy):
    g = Image.new("L", img.size, 0)
    ImageDraw.Draw(g).ellipse([cx - boy / 2 - 6, cy - boy / 2 - 2, cx + boy / 2 + 6, cy + boy / 2 + 12], fill=200)
    img.paste((0, 0, 0), (0, 0), g.filter(ImageFilter.GaussianBlur(16)))
    img.paste(logo(boy), (int(cx - boy / 2), int(cy - boy / 2)), logo(boy))


def lamba(img, cx, ty, en, parlak):
    """Tepe lambası (kendi çizimimiz): cam kubbe, iç ışık, siyah taban."""
    k, yuk = 3, int(en * 1.22)
    kat = Image.new("RGBA", (int(en * 1.5) * k, int(yuk * 1.15) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(kat)
    X, w, h = kat.width / 2, en * k, yuk * k
    ust_, alt_ = 10 * k, 10 * k + h * .74
    d.rounded_rectangle([X - w * .40, ust_, X + w * .40, alt_ + w * .2], w * .36, fill=(150 + int(50 * parlak), 6, 16, 245), outline=(255, 120, 110, 255), width=3 * k)
    ic = Image.new("RGBA", kat.size, (0, 0, 0, 0))
    di = ImageDraw.Draw(ic)
    di.ellipse([X - w * .3, ust_ + h * .16, X + w * .3, ust_ + h * .72], fill=(255, 90, 60, int(120 + 110 * parlak)))
    di.ellipse([X - w * .13, ust_ + h * .30, X + w * .13, ust_ + h * .54], fill=(255, 240, 215, int(170 + 85 * parlak)))
    kat = Image.alpha_composite(kat, ic.filter(ImageFilter.GaussianBlur(w * .055)))
    d = ImageDraw.Draw(kat)
    for a in (-.27, -.14, .14, .27):                                    # camın dikey olukları
        d.line([(X + w * a, ust_ + h * .14), (X + w * a, alt_)], fill=(255, 150, 140, 60), width=3 * k)
    par = Image.new("RGBA", kat.size, (0, 0, 0, 0))
    ImageDraw.Draw(par).rounded_rectangle([X - w * .33, ust_ + h * .10, X - w * .24, ust_ + h * .52], w * .045, fill=(255, 255, 255, 150))
    kat = Image.alpha_composite(kat, par.filter(ImageFilter.GaussianBlur(3 * k)))
    d = ImageDraw.Draw(kat)
    d.rounded_rectangle([X - w * .45, alt_, X + w * .45, alt_ + h * .08], 8 * k, fill=(150, 8, 16, 255))
    d.rounded_rectangle([X - w * .52, alt_ + h * .075, X + w * .52, alt_ + h * .25], 14 * k, fill=(20, 20, 24, 255))
    d.line([(X - w * .49, alt_ + h * .10), (X + w * .49, alt_ + h * .10)], fill=(120, 120, 130, 255), width=2 * k)
    kat = kat.resize((kat.width // k, kat.height // k), Image.LANCZOS)
    img.paste(kat, (int(cx - kat.width / 2), int(ty)), kat)


def ust_bant(img, t="KAYSERİ GÜNCEL HABER", y=470):
    d = ImageDraw.Draw(img)
    f = yazi("egik", 58)
    w = gen(t, f)
    x = 540 - w / 2 + 40
    for i in range(3):
        serit(d, x - 150 + i * 36, y - 40, x - 128 + i * 36, y + 40, KIRMIZI, 10)
    serit(d, x - 34, y - 40, x + w + 34, y + 40, (22, 22, 27), 12)
    d.text((x, y), t, font=f, fill=BEYAZ, anchor="lm")


def acilis(etiket="SON DAKİKA!", parlak=1.0, tarih=None):
    """1. sahne. parlak 0-1: lambanın yanıp sönmesi."""
    img = zemin(True).copy()
    img = isik(img, 868, 700, 300, (255, 40, 30), .22 + .38 * parlak)
    logo_koy(img, 540, 345, 190)
    ust_bant(img, y=510)
    k = etiket.split()
    a, b = k[0], " ".join(k[1:])
    d = ImageDraw.Draw(img)
    serit(d, 40, 610, 700, 920, KIRMIZI, 40, 9)
    serit(d, 10, 930, 1040, 1230, (18, 18, 23), 40, 14)
    d.line([(80, 611), (740, 602)], fill=(255, 150, 120), width=4)
    d.line([(-20, 1236), (1010, 1222)], fill=(255, 60, 50), width=5)
    golgeli(img, (118, 762), a, sigdir(a, "egik", 560, 360), BEYAZ, "lm", 14)
    golgeli(img, (512, 1078), b, sigdir(b, "egik", 890, 350), BEYAZ, "mm", 14)
    lamba(img, 868, 560, 268, parlak)
    d = ImageDraw.Draw(img)
    if tarih:
        golgeli(img, (540, 1330), tarih, sigdir(tarih, "egik", 800, 84), SARI)
    y = 1450
    d.rectangle([0, y - 62, W, y + 62], fill=(14, 14, 18))
    d.line([(0, y - 62), (W, y - 62)], fill=(70, 70, 78), width=2)
    for i, (s, t1, t2) in enumerate((("duyuru", "KAYSERİ'DEN", "HABERLER"), ("onay", "TEYİT EDİLMİŞ", "BİLGİ"), ("insanlar", "ORTAK", "GÖNDERİ"))):
        x = 118 + i * 300
        d.ellipse([x - 10, y - 38, x + 66, y + 38], fill=KIRMIZI)
        d.text((x + 28, y), chr(SIMGE[s]), font=yazi("simge", 46), fill=BEYAZ, anchor="mm")
        d.text((x + 82, y - 19), t1, font=sigdir(t1, "kalin", 190, 38), fill=BEYAZ, anchor="lm")
        d.text((x + 82, y + 20), t2, font=sigdir(t2, "kalin", 190, 38), fill=(255, 70, 70), anchor="lm")
    return img


def _yaprak(img, x, y, w, h, t, alt1, alt2):
    """Tarih yaprağı: olayın günü + iki satırlık özet."""
    g = Image.new("L", img.size, 0)
    ImageDraw.Draw(g).rounded_rectangle([x, y + 10, x + w, y + h + 12], 30, fill=190)
    img.paste((0, 0, 0), (0, 0), g.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + w, y + h], 28, fill=(240, 240, 243))
    d.rounded_rectangle([x, y, x + w, y + 112], 28, fill=KIRMIZI)
    d.rectangle([x, y + 70, x + w, y + 112], fill=KIRMIZI)
    for i in range(4):
        cx = x + w * (i + .5) / 4
        d.ellipse([cx - 11, y + 12, cx + 11, y + 34], fill=(70, 4, 10))
        d.rounded_rectangle([cx - 6, y - 24, cx + 6, y + 24], 6, fill=(95, 95, 102))
    cx = x + w / 2
    s = f"{t.day} {AYLAR[t.month - 1]} {t.year}"
    d.text((cx, y + 72), s, font=sigdir(s, "kalin", w - 40, 56), fill=BEYAZ, anchor="mm")
    s = GUNLER[t.weekday()]
    bosluk = (h - 112) / 3
    d.text((cx, y + 112 + bosluk * .55), s, font=sigdir(s, "kalin", w - 50, 92), fill=(20, 20, 24), anchor="mm")
    d.text((cx, y + 112 + bosluk * 1.45), alt1, font=sigdir(alt1, "kalin", w - 40, 78), fill=KOYU, anchor="mm")
    d.text((cx, y + 112 + bosluk * 2.35), alt2, font=sigdir(alt2, "kalin", w - 40, 78), fill=KIRMIZI, anchor="mm")


def _baslik_serit(img, etiket):
    logo_koy(img, 540, 326, 180)
    d = ImageDraw.Draw(img, "RGBA")
    f = yazi("egik", 104)
    w = gen(etiket, f)
    for i, (dy, u) in enumerate(((-34, 210), (0, 270), (34, 210))):         # ışık çizgileri
        for s in (-1, 1):
            for j in range(u):
                X = 540 + s * (w / 2 + 40 + j)
                d.line([(X, 500 + dy - 2), (X, 500 + dy + 2)], fill=(255, 40, 40, int(230 * (1 - j / u))))
    serit(d, 540 - w / 2 - 50, 438, 540 + w / 2 + 50, 562, KIRMIZI, 16)
    d.line([(540 - w / 2 - 30, 438), (540 + w / 2 + 64, 438)], fill=(255, 130, 120, 255), width=3)
    golgeli(img, (540, 500), etiket, f, BEYAZ, golge=6)


def _manset(img, k, alan0, alan1):
    """Üstte beyaz, altta kocaman sarı manşet; verilen dikey aralığa ortalanır."""
    # manşet: üstte beyaz, altta kocaman sarı
    bol_ust = min(200, (alan1 - alan0) * .42)
    u, fu = bol(ust(k["ust"]), "kalin", 900, 116, 2, 56, bol_ust)
    hu = fu.size * .93
    v, fv = bol(ust(k["vurgu"]), "kalin", 900, 300, 2, 80, alan1 - alan0 - hu * len(u) - 26, .86)
    hv = fv.size * .86
    top = hu * len(u) + hv * len(v) + 26
    y = alan0 + (alan1 - alan0 - top) / 2
    for s in u:
        golgeli(img, (540, y + hu / 2), s, fu, BEYAZ)
        y += hu
    y += 26
    for s in v:
        golgeli(img, (540, y + hv / 2), s, fv, SARI)
        y += hv


def haber(k, adim=9, etiket="SON DAKİKA", detay=True):
    """2. sahne. k: ust, vurgu, maddeler[{simge, ust, vurgu, alt}], tarih, yaprak(2). adim: kaç bilgi satırı görünsün."""
    img = zemin(False).copy()
    _baslik_serit(img, etiket)
    _manset(img, k, 588, 1012)
    # sol: tarih yaprağı, sağ: bilgiler
    _yaprak(img, 90, 1055, 390, 385, k["tarih"], ust(k["yaprak"][0]), ust(k["yaprak"][1]))
    d = ImageDraw.Draw(img)
    M = k["maddeler"][:3]
    adimy = 385 / 3
    for i, m in enumerate(M[:adim]):
        cy = 1055 + adimy * (i + .5)
        d.ellipse([512, cy - 54, 620, cy + 54], fill=(16, 16, 20), outline=KIRMIZI, width=4)
        d.text((566, cy), chr(SIMGE.get(m.get("simge"), SIMGE["duyuru"])), font=yazi("simge", 62), fill=BEYAZ, anchor="mm")
        d.line([(638, cy - 48), (638, cy + 48)], fill=(120, 120, 128), width=3)
        L = [(ust(m.get(a) or ""), r) for a, r in (("ust", BEYAZ), ("vurgu", (255, 62, 62)), ("alt", BEYAZ)) if m.get(a)]
        yk = 40 if len(L) == 3 else 48
        for j, (s, r) in enumerate(L):
            d.text((658, cy + (j - (len(L) - 1) / 2) * yk), s, font=sigdir(s, "kalin", 352, 44 if len(L) == 3 else 52), fill=r, anchor="lm")
    if detay:
        golgeli(img, (540, 1525), "DETAYLAR AÇIKLAMADA", yazi("egik", 98), BEYAZ, golge=8, kontur=7, kontur_renk=KIRMIZI)
    alt_imza(img, 1624)
    return img


def _foto_kutu(yol, w, h):
    """Fotoğrafı kutuya sığdırır; dik portre kırpılmaz, kendi bulanık zeminine oturur."""
    im = Image.open(yol).convert("RGB")
    def ort(g, a, b, ust_pay=.35):
        o = max(a / g.width, b / g.height)
        g = g.resize((max(a, round(g.width * o)), max(b, round(g.height * o))), Image.LANCZOS)
        x, y = (g.width - a) // 2, int((g.height - b) * ust_pay)
        return g.crop((x, y, x + a, y + b))
    if im.width >= im.height * 1.15:
        return ort(im, w, h)
    zemin_ = ort(im, w, h).filter(ImageFilter.GaussianBlur(28)).point(lambda v: v * 5 // 10)
    pw = min(int(w * .62), int(h * max(.72, im.width / im.height)))
    zemin_.paste(ort(im, pw, h, .12), ((w - pw) // 2, 0))
    return zemin_


def foto_sahne(k, f, etiket="SON DAKİKA"):
    """Fotoğraflı sahne (kapak da bu olur): logo, şerit, fotoğraf + künye, altında manşet."""
    img = zemin(False).copy()
    _baslik_serit(img, etiket)
    x0, y0, w, h, e = 80, 592, 920, 560, 34
    maske = Image.new("L", (w, h), 0)
    ImageDraw.Draw(maske).polygon([(e, 0), (w, 0), (w - e, h), (0, h)], fill=255)
    d = ImageDraw.Draw(img)
    d.polygon([(x0 + e - 9, y0 - 7), (x0 + w + 10, y0 - 7), (x0 + w - e + 9, y0 + h + 7), (x0 - 10, y0 + h + 7)], fill=KIRMIZI)
    kutu = _foto_kutu(f["dosya"], w, h)
    dk = ImageDraw.Draw(kutu, "RGBA")
    dk.rectangle([0, h - 46, w, h], fill=(0, 0, 0, 165))
    dk.text((22, h - 23), "ARŞİV FOTOĞRAFI", font=yazi("kalin", 30), fill=(255, 214, 80, 255), anchor="lm")
    dk.text((w - e - 18, h - 23), f["kart"], font=sigdir(f["kart"], "orta", 560, 27, 16), fill=(235, 235, 238, 255), anchor="rm")
    img.paste(kutu, (x0, y0), maske)
    _manset(img, k, 1172, 1462)
    golgeli(img, (540, 1532), "DETAYLAR AÇIKLAMADA", yazi("egik", 88), BEYAZ, golge=8, kontur=7, kontur_renk=KIRMIZI)
    alt_imza(img, 1624)
    return img


def alt_imza(img, y):
    d = ImageDraw.Draw(img)
    f = yazi("orta", 36)
    t = f"{SAYFA}   ×   {BIZ}"
    w = gen(t, f)
    d.rounded_rectangle([540 - w / 2 - 34, y - 31, 540 + w / 2 + 34, y + 31], 31, fill=(22, 24, 30), outline=(70, 72, 80), width=2)
    d.text((540, y), t, font=f, fill=BEYAZ, anchor="mm")


def kapanis():
    img = zemin(True).copy()
    logo_koy(img, 540, 540, 420)
    golgeli(img, (540, 870), "HABERİN DETAYLARI", yazi("egik", 118), BEYAZ)
    d = ImageDraw.Draw(img)
    serit(d, 150, 945, 930, 1105, KIRMIZI, 22)
    golgeli(img, (540, 1025), "AÇIKLAMADA", yazi("egik", 160), BEYAZ, golge=6)
    for i in range(3):
        d.text((540, 1165 + i * 58), chr(SIMGE["asagi"]), font=yazi("simge", 78), fill=(SARI, KIRMIZI, SARI)[i], anchor="mm")
    golgeli(img, (540, 1385), "GELİŞMELER İÇİN TAKİPTE KALIN", yazi("egik", 70), SARI)
    alt_imza(img, 1480)
    golgeli(img, (540, 1570), "NeHaberÖzet", yazi("kalin", 74), BEYAZ)
    d = ImageDraw.Draw(img)
    d.text((540, 1634), BIZ_LINK, font=yazi("orta", 42), fill=(235, 235, 238), anchor="mm")
    return img
