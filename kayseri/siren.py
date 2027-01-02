"""Kayseri ortak Reels'inin "Siren ışığı" tasarımı (2 Ocak 2027, Serdar'ın seçimi): siyah zemin, yanıp sönen kırmızı halkalar.

Sahneler: 1) ilk karede dev ilçe adı + olay   2) varsa gerçek fotoğraf   3) bilgiler kutu kutu gelir   4) yorum sorusu.
Ses, süre, soru ve video kar_ekrani.py ile aynı; yalnız çizim burada. Başka tasarıma dönmek için kayseri/ayar.json "tasarim": "kar" ya da "kirmizi".
"""
import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from kayseri import kar_ekrani as K, kart

W, H = 1080, 1920
BEYAZ, AL, KOYU, SIYAH, GRI = (255, 255, 255), (226, 16, 32), (120, 0, 12), (11, 10, 13), (170, 168, 176)


@lru_cache(None)
def F(boy):
    return ImageFont.truetype(K.os.path.join(K.HERE, "fonts", "Anton_400.ttf"), boy)


_d = ImageDraw.Draw(Image.new("L", (4, 4)))


def sig(t, en, boy):
    while boy > 28 and _d.textlength(t, font=F(boy)) > en:
        boy -= 2
    return F(boy)


def bol(t, en, boy, satir):
    """En çok `satir` satıra dengeli böler, en büyük okunan boyu seçer: (satırlar, boy)."""
    k, en_iyi = t.split(), None
    for n in range(1, min(satir, len(k)) + 1):
        if n == 1:
            bolmeler = [[" ".join(k)]]
        elif n == 2:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:])] for i in range(1, len(k))]
        else:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:j]), " ".join(k[j:])] for i in range(1, len(k)) for j in range(i + 1, len(k))]
        L = min(bolmeler, key=lambda b: max(_d.textlength(x, font=F(100)) for x in b))
        s = boy
        while s > 30 and max(_d.textlength(x, font=F(s)) for x in L) > en:
            s -= 2
        if en_iyi is None or s > en_iyi[1] * 1.15:
            en_iyi = (L, s)
    return en_iyi


def yaz(d, y, L, boy, renk, aralik=1.2, **kw):
    for s in L:
        d.text((540, y + boy * .56), s, font=F(boy), fill=renk, anchor="mm", **kw)
        y += boy * aralik
    return y


@lru_cache(maxsize=64)
def _isima(adim, cy):
    g = Image.new("L", (W // 4, H // 4), 0)
    d = ImageDraw.Draw(g)
    guc = .55 + .45 * math.sin(adim / 20 * math.tau)
    d.ellipse([W / 8 - 150, cy / 4 - 150, W / 8 + 150, cy / 4 + 150], fill=int(190 * guc))
    return g.filter(ImageFilter.GaussianBlur(52)).resize((W, H), Image.BILINEAR)


def _taban(t, cy, logo_y=310, logo_boy=170):
    img = Image.new("RGB", (W, H), SIYAH)
    img.paste(KOYU, (0, 0), _isima(int(t * 20) % 20, cy))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(4):
        r = (t * 260 + i * 260) % 1040 + 80
        d.ellipse([540 - r, cy - r, 540 + r, cy + r], outline=AL + (int(170 * (1 - r / 1120)),), width=7)
    d.rounded_rectangle([34, 34, W - 34, H - 34], 46, outline=AL + (255,), width=12)
    kart.logo_koy(img, 540, logo_y, logo_boy)
    return img


def _imza(img):
    ImageDraw.Draw(img).text((540, 1590), kart.SAYFA, font=F(46), fill=BEYAZ, anchor="mm")
    return img


def _etiket(d, cy, t):
    f = sig(t, 820, 60)
    w = _d.textlength(t, font=f) + 90
    d.rounded_rectangle([540 - w / 2, cy - 48, 540 + w / 2, cy + 48], 48, fill=AL)
    d.text((540, cy), t, font=f, fill=BEYAZ, anchor="mm")


def manset(k, etiket, p, t):
    """1. sahne: dev ilçe adı, altında olay."""
    img = _taban(t, 760)
    yer = K.ilce(k)
    a, b = K._olay(k, yer)
    d = ImageDraw.Draw(img)
    _etiket(d, 498, etiket)
    ad = K.BUYUK(yer)
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(kat).text((540, 740), ad, font=sig(ad, 920, 340), fill=BEYAZ, anchor="mm", stroke_width=8, stroke_fill=AL)
    K.olcekli(img, kat, 1.12 - .12 * min(1.0, p * 5), 540, 740)
    d = ImageDraw.Draw(img)
    # olay yazısı, sayfa adının üstünde kalacak en büyük boyda
    en_boy = 200
    while True:
        L, boy = bol(K.BUYUK(a), 900, en_boy, 3)
        L2, boy2 = bol(K.BUYUK(b), 900, min(100, int(en_boy * .6)), 2)
        if 925 + len(L) * boy * 1.2 + 62 + len(L2) * boy2 * 1.18 <= 1520 or en_boy <= 70:
            break
        en_boy -= 10
    if p > .12:
        y = yaz(d, 925, L, boy, AL, stroke_width=6, stroke_fill=BEYAZ)
        if p > .25:
            d.line([(300, y + 34), (780, y + 34)], fill=AL, width=8)
            yaz(d, y + 62, L2, boy2, BEYAZ, aralik=1.18)
    return _imza(img)


def foto_sahne(k, f, etiket, p, t):
    img = _taban(t, 900)
    d = ImageDraw.Draw(img)
    _etiket(d, 490, K.BUYUK(K.ilce(k)))
    d.rounded_rectangle([66, 586, 1014, 1154], 36, fill=AL)
    kutu = kart._foto_kutu(f["dosya"], 920, 540)
    dk = ImageDraw.Draw(kutu, "RGBA")
    dk.rectangle([0, 494, 920, 540], fill=(0, 0, 0, 165))
    dk.text((20, 517), "ARŞİV FOTOĞRAFI", font=K.F(K.M9, 24), fill=(255, 214, 80), anchor="lm")
    dk.text((900, 517), K.temiz(f["kart"]), font=K.sig(K.temiz(f["kart"]), K.M7, 520, 24, 16), fill=(235, 235, 238), anchor="rm")
    maske = Image.new("L", kutu.size, 0)
    ImageDraw.Draw(maske).rounded_rectangle([0, 0, 919, 539], 24, fill=255)
    img.paste(kutu, (80, 600), maske)
    L, boy = bol(K.BUYUK(f"{k['ust']}: {k['vurgu']}"), 900, 90, 3)
    yaz(d, 1200, L, boy, BEYAZ)
    return _imza(img)


def _kutular(k):
    """Üç bilgi kutusunun yazı boyu: hepsi 620-1520 arasına sığsın."""
    metinler = [K.BUYUK(" ".join(str(m.get(a) or "") for a in ("ust", "vurgu", "alt") if m.get(a))) for m in k["maddeler"][:3]]
    en_boy = 80
    while True:
        parcalar = [bol(x, 820, en_boy, 3) for x in metinler]
        yukler = [len(L) * boy * 1.2 + 70 for L, boy in parcalar]
        if sum(yukler) + 56 * (len(yukler) - 1) <= 900 or en_boy <= 44:
            return parcalar, yukler
        en_boy -= 4


def bilgiler(k, adim, p, t):
    """3. sahne: ilk `adim` bilgi kutusu; sonuncusu büyüyerek gelir."""
    img = _taban(t, 900, 300, 150)
    d = ImageDraw.Draw(img)
    ad = K.BUYUK(K.ilce(k))
    d.text((540, 450), ad, font=sig(ad, 900, 110), fill=BEYAZ, anchor="mm")
    d.text((540, 548), f"{k['tarih'].day} {kart.AYLAR[k['tarih'].month - 1]} {k['tarih'].year}", font=F(48), fill=AL, anchor="mm")
    y = 620
    parcalar, yukler = _kutular(k)
    for i, ((L, boy), yuk) in enumerate(zip(parcalar[:adim], yukler)):
        q = 1 if i < adim - 1 else K.zipla(p)
        kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        c = ImageDraw.Draw(kat)
        c.rounded_rectangle([90, y, 990, y + yuk], 34, fill=(18, 14, 18, 235), outline=AL, width=7)
        c.ellipse([504, y - 30, 576, y + 42], fill=AL)
        c.text((540, y + 6), str(i + 1), font=F(46), fill=BEYAZ, anchor="mm")
        yaz(c, y + 46, L, boy, BEYAZ)
        K.olcekli(img, kat, .6 + .4 * q, 540, y + yuk / 2)
        y += yuk + 56
    return _imza(img)


def kapanis(k, p, t):
    """4. sahne: yorum sorusu; ağır haberde yalnız takip çağrısı."""
    img = _taban(t, 820, 340, 200)
    s = K.soru(k)
    satirlar = s or ["GELİŞMELER İÇİN", "TAKİPTE KALIN"]
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(kat)
    boy = min(sig(x, 880, 180).size for x in satirlar)
    c.text((540, 720), satirlar[0], font=F(boy), fill=BEYAZ, anchor="mm")
    c.text((540, 720 + boy * 1.25), satirlar[1], font=F(boy), fill=AL, anchor="mm", stroke_width=6, stroke_fill=BEYAZ)
    K.olcekli(img, kat, .7 + .3 * K.zipla(p * 3), 540, 830)
    d = ImageDraw.Draw(img)
    cagri = "YORUMA YAZ" if s else "DETAY AÇIKLAMADA"
    d.rounded_rectangle([230, 1190, 850, 1330], 70, fill=AL)
    d.text((540, 1262), cagri, font=sig(cagri, 560, 80), fill=BEYAZ, anchor="mm")
    d.text((540, 1450), kart.BIZ_LINK, font=K.F(K.M7, 40), fill=GRI, anchor="mm")
    return _imza(img)


def uret(k, out, etiket="SON DAKİKA"):
    """video.uret ile aynı sözleşme: (video, kapak)."""
    import sys
    return K.uret(k, out, etiket, cizim=sys.modules[__name__])
