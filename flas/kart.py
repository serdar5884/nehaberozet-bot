"""Gün içi (flaş) Reels'in son dakika tasarımı, 1080x1920: kırmızı-siyah tema, NeHaberÖzet logosu.

Sahneler: açılış (SON DAKİKA! ya da FLAŞ HABER! + tepe lambası + kanca), her haber için fotoğraflı kart, kapanış.
Önemli yazılar x 130-950, y 240-1590 arasında: uzun ekranlı telefon yanlardan kırpınca, Instagram düğmeleri ve
ızgara kırpması üstüne gelince okunur kalır. Aynı alan 4:5 slayt olarak da kesilir (dilim()).
"""
import math
import os
import re
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(os.path.dirname(HERE), "gorseller", "logo_yuvarlak_onizleme.png")
W, H = 1080, 1920
SOL, SAG = 130, 950
FOTO = (0, 396, W, 956)                 # fotoğraf alanı (alt kenarı eğik kesilir)
SIYAH, KIRMIZI, SARI, BEYAZ = (8, 8, 11), (222, 14, 28), (255, 196, 0), (255, 255, 255)
AYLAR = "OCAK ŞUBAT MART NİSAN MAYIS HAZİRAN TEMMUZ AĞUSTOS EYLÜL EKİM KASIM ARALIK".split()
GUNLER = "PAZARTESİ SALI ÇARŞAMBA PERŞEMBE CUMA CUMARTESİ PAZAR".split()
HESAP = "@nehaberozet"
# simge.ttf: Material Design Icons'tan seçilmiş simgeler
SIMGE = {"duyuru": 983270, "takvim": 986647, "asagi": 984878, "para": 983474, "spor": 984248, "adliye": 983707, "bina": 985489,
         "yangin": 983608, "kaza": 988687, "operasyon": 987454, "polis": 987451, "saglik": 984815, "kar": 984855, "elektrik": 983617,
         "su": 984460, "okul": 984180, "insanlar": 985161, "tren": 984364, "otobus": 983271, "ucak": 983069, "deprem": 985211,
         "yagmur": 984470, "firtina": 984477, "tarim": 985234, "yol": 984162, "uyari": 983078, "meclis": 983152, "fabrika": 983567}
KAT_SIMGE = {"Ekonomi": "para", "Spor": "spor", "Siyaset": "meclis"}
# fotoğrafı bulunamayan haberde konuya uygun simge (manşetteki kelimeye göre, ilk eşleşen)
KONU_SIMGE = [(r"deprem", "deprem"), (r"patlama|yangın|alev", "yangin"), (r"kaza(?!n)|çarpış|devril", "kaza"),
              (r"okul|öğrenci|öğretmen|üniversite|sınav|\byks\b|\blgs\b", "okul"), (r"\bkar\b|buzlanma|don uyarısı", "kar"),
              (r"yağış|yağmur|\bsel\b", "yagmur"), (r"fırtına|rüzgar", "firtina"), (r"hastane|sağlık|aşı\b|aşısı|ilaç|salgın|doktor", "saglik"),
              (r"gözaltı|tutukla|operasyon|yakalan", "operasyon"), (r"dava|mahkeme|ceza|yargı|soruşturma|savcı", "adliye"),
              (r"saldırı|füze|savaş|çatışma|bomba|hedef al|\basker", "uyari"), (r"polis|jandarma", "polis"),
              (r"protesto|gösteri|grev|miting|nüfus", "insanlar"), (r"uçak|uçuş|havalimanı", "ucak"), (r"tren|metro", "tren"),
              (r"elektrik", "elektrik"), (r"baraj|\bsu\b", "su"), (r"zam(?!an)|lira|maaş|ücret|faiz|enflasyon|emekli|vergi|altın(?!d|c)|dolar", "para"),
              (r"çiftçi|tarım|hasat", "tarim"), (r"otoyol|köprü|trafik", "yol"), (r"meclis|tbmm|bakanlı|cumhurbaşkan|parti", "meclis"),
              (r"üretim|fabrika|ihracat", "fabrika")]


def konu_simge(k):
    b = str(k.get("baslik", "")).replace("I", "ı").replace("İ", "i").lower()
    if k.get("kategori") == "Spor":            # futbol topu yalnız futbol haberine
        return "duyuru" if re.search(r"basket|voley|hentbol|tenis|satranç|güreş|yüzme|atletizm|formula|olimpiyat", b) else "spor"
    return next((s for r, s in KONU_SIMGE if re.search(rf"\b(?:{r})", b)), KAT_SIMGE.get(k.get("kategori"), "duyuru"))


def ust(t):
    return str(t).replace("i", "İ").replace("ı", "I").upper()


@lru_cache(None)
def yazi(tip, boy):
    ad = {"egik": "BarlowCondensed_900Black_Italic", "kalin": "BarlowCondensed_800ExtraBold", "orta": "BarlowCondensed_700Bold", "simge": "simge"}[tip]
    return ImageFont.truetype(os.path.join(HERE, "fonts", ad + ".ttf"), int(boy))


_olc = ImageDraw.Draw(Image.new("L", (4, 4)))


def gen(t, f):
    return _olc.textlength(t, font=f)


def sigdir(t, tip, en, boy, alt=24):
    while boy > alt and gen(t, yazi(tip, boy)) > en:
        boy -= 2
    return yazi(tip, boy)


def satirla(t, f, en):
    """Kelime kelime sarar."""
    L, s = [], ""
    for k in t.split():
        y = f"{s} {k}".strip()
        if s and gen(y, f) > en:
            L.append(s)
            s = k
        else:
            s = y
    L = L + [s] if s else L
    if len(L) == 2:                            # iki satır dengeli bölünsün (ikinci satırda tek kelime kalmasın)
        k = t.split()
        L = min(([" ".join(k[:i]), " ".join(k[i:])] for i in range(1, len(k))), key=lambda b: max(gen(x, f) for x in b))
    return L


def golgeli(img, xy, t, f, renk, anchor="mm", golge=10, kontur=0, kontur_renk=None):
    w = int(gen(t, f)) + 140
    h = int(f.size * 1.3) + 120                # gölge yalnız yazının çevresinde hesaplanır (hız)
    x0 = int(xy[0] - (w / 2 if anchor[0] == "m" else 70 if anchor[0] == "l" else w - 70))
    y0 = int(xy[1] - h / 2)
    g = Image.new("L", (w, h), 0)
    ImageDraw.Draw(g).text((xy[0] - x0 + 4, xy[1] - y0 + 7), t, font=f, fill=210, anchor=anchor, stroke_width=kontur)
    img.paste((0, 0, 0), (x0, y0), g.filter(ImageFilter.GaussianBlur(golge)))
    ImageDraw.Draw(img).text(xy, t, font=f, fill=renk, anchor=anchor, stroke_width=kontur, stroke_fill=kontur_renk)


def isik(img, cx, cy, r, renk, guc=1.0):
    k = 8
    b = Image.new("L", (W // k, H // k), 0)
    ImageDraw.Draw(b).ellipse([(cx - r) / k, (cy - r) / k, (cx + r) / k, (cy + r) / k], fill=int(255 * guc))
    b = b.filter(ImageFilter.GaussianBlur(r / k / 2.2)).resize((W, H), Image.BICUBIC)
    return ImageChops.add(img, Image.merge("RGB", [b.point(lambda v, c=c: v * c // 255) for c in renk]))


def serit(d, x0, y0, x1, y1, renk, egim=34, yuk=0):
    d.polygon([(x0 + egim, y0), (x1 + egim, y0 - yuk), (x1 - egim, y1 - yuk), (x0 - egim, y1)], fill=renk)


@lru_cache(None)
def zemin(acilis):
    img = Image.new("RGB", (W, H), SIYAH)
    img = isik(img, 540, 620 if acilis else 300, 640 if acilis else 430, (150, 0, 12), .95 if acilis else .85)
    if not acilis:
        img = isik(img, 540, 1230, 420, (110, 0, 10), .55)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(-10, 30):
        d.line([(i * 90, 0), (i * 90 - 560, H)], fill=(255, 255, 255, 7), width=26)
    for y in range(210, 900 if acilis else 400, 20):
        for x in range(20, W, 20):
            a = int(46 * max(0, 1 - math.hypot(x - 90, y - 330) / 520) + 46 * max(0, 1 - math.hypot(x - 1000, y - 330) / 420))
            if a > 3:
                d.ellipse([x, y, x + 5, y + 5], fill=(255, 60, 60, a))
    alt = Image.new("L", (1, H), 0)
    for y in range(H):
        alt.putpixel((0, y), int(255 * min(1, max(0, (y - 1590) / 280)) * .85))
    img.paste((5, 5, 8), (0, 0), alt.resize((W, H)))
    return img


@lru_cache(None)
def logo(boy):
    return Image.open(LOGO).convert("RGBA").resize((boy, boy), Image.LANCZOS)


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
    for a in (-.27, -.14, .14, .27):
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


def _ad(d, x, y, f):
    """Ne·Haber·Özet: siyah zeminde logodaki renk düzeni (kırmızı yerine okunaklı sarı)."""
    for p, r in (("NE", SARI), ("HABER", BEYAZ), ("ÖZET", SARI)):
        d.text((x, y), p, font=f, fill=r, anchor="lm")
        x += gen(p, f)


def ust_bant(img, y):
    d = ImageDraw.Draw(img)
    f = yazi("egik", 62)
    w = gen("NEHABERÖZET", f)
    x = 540 - w / 2 + 40
    for i in range(3):
        serit(d, x - 150 + i * 36, y - 40, x - 128 + i * 36, y + 40, KIRMIZI, 10)
    serit(d, x - 34, y - 40, x + w + 34, y + 40, (22, 22, 27), 12)
    _ad(d, x, y, f)


def acilis(etiket="FLAŞ HABER!", kanca="", tarih=None, adet=6, parlak=1.0):
    img = zemin(True).copy()
    img = isik(img, 838, 690, 300, (255, 40, 30), .22 + .38 * parlak)
    logo_koy(img, 540, 335, 190)
    ust_bant(img, 496)
    a, b = etiket.split()[0], " ".join(etiket.split()[1:])
    d = ImageDraw.Draw(img)
    serit(d, 40, 590, 690, 880, KIRMIZI, 40, 9)
    serit(d, 10, 890, 1040, 1170, (18, 18, 23), 40, 14)
    d.line([(80, 591), (730, 582)], fill=(255, 150, 120), width=4)
    d.line([(-20, 1176), (1010, 1162)], fill=(255, 60, 50), width=5)
    golgeli(img, (SOL + 4, 732), a, sigdir(a, "egik", 510, 340), BEYAZ, "lm", 14)
    golgeli(img, (538, 1026), b, sigdir(b, "egik", 800, 320), BEYAZ, "mm", 14)
    lamba(img, 838, 545, 256, parlak)
    if kanca:
        t, s = ust(kanca), 110
        while s > 50 and (len(satirla(t, yazi("egik", s), 820)) > 2 or max(gen(x, yazi("egik", s)) for x in satirla(t, yazi("egik", s), 820)) > 820):
            s -= 2
        L = satirla(t, yazi("egik", s), 820)
        for i, x in enumerate(L):
            golgeli(img, (540, 1290 + (i - (len(L) - 1) / 2) * s * .95), x, yazi("egik", s), SARI)
    y = 1475
    d = ImageDraw.Draw(img)
    d.rectangle([0, y - 62, W, y + 62], fill=(14, 14, 18))
    d.line([(0, y - 62), (W, y - 62)], fill=(70, 70, 78), width=2)
    gun = (f"{tarih.day} {AYLAR[tarih.month - 1]}", GUNLER[tarih.weekday()]) if tarih else ("GÜNDEMDEN", "KISACA")
    for i, (s, t1, t2) in enumerate((("duyuru", "ÖNE ÇIKAN", f"{adet} HABER"), ("takvim",) + gun, ("asagi", "DETAYLAR", "AÇIKLAMADA"))):
        x = 142 + i * 280
        d.ellipse([x - 10, y - 38, x + 66, y + 38], fill=KIRMIZI)
        d.text((x + 28, y), chr(SIMGE[s]), font=yazi("simge", 46), fill=BEYAZ, anchor="mm")
        d.text((x + 80, y - 19), t1, font=sigdir(t1, "kalin", 172, 38), fill=BEYAZ, anchor="lm")
        d.text((x + 80, y + 20), t2, font=sigdir(t2, "kalin", 172, 38), fill=(255, 70, 70), anchor="lm")
    return img


def ayir(baslik, vurgu=""):
    """Manşeti (beyaz üst, sarı vurgu) diye ikiye ayırır. vurgu manşetin birebir sonu değilse son kelimeler vurgulanır."""
    b = " ".join(str(baslik).split()).strip(" .")
    v = " ".join(str(vurgu or "").split()).strip(" .")
    k = b.split()
    if v and ust(b).endswith(" " + ust(v)) and len(v) <= len(b) * .7:
        u, v = b[:len(b) - len(v)].split(), b[len(b) - len(v):]
        if len(u) > 1 and re.search(r"\d", u[-1]):              # "56 / ASKER ÖLDÜ" olmasın: sayı vurguda kalsın
            v = f"{u.pop()} {v}"
        return " ".join(u), v
    if len(k) < 3:
        return "", b
    n = 2
    while n < len(k) - 1 and len(" ".join(k[-n:])) < 9:
        n += 1
    return " ".join(k[:-n]), " ".join(k[-n:])


def _manset(img, baslik, vurgu, y0, y1, adim):
    u, v = ayir(ust(baslik), ust(vurgu or ""))
    en = SAG - SOL + 30
    en_iyi = None
    for sv in range(170, 60, -4):                       # vurgu üstten belirgin büyük; ikisi birlikte alana sığacak
        for oran in (.72, .82, .95):
            su = max(54, int(min(sv * oran, 104)))
            Lu, Lv = satirla(u, yazi("kalin", su), en), satirla(v, yazi("kalin", sv), en)
            top = len(Lu) * su * .98 + len(Lv) * sv * .92 + 14
            if len(Lu) > 3 or len(Lv) > 2 or top > y1 - y0 or any(gen(x, yazi("kalin", sv)) > en for x in Lv) or any(gen(x, yazi("kalin", su)) > en for x in Lu):
                continue
            puan = sv * len(" ".join(Lv)) ** .5 + su * 1.6 * len(" ".join(Lu)) ** .5 - 40 * (len(Lv) - 1)
            if en_iyi is None or puan > en_iyi[0]:
                en_iyi = (puan, Lu, su, Lv, sv, top)
    if en_iyi is None:                                  # çok uzun manşet: küçült
        su = sv = 58
        Lu, Lv = satirla(u, yazi("kalin", su), en), satirla(v, yazi("kalin", sv), en)
        en_iyi = (0, Lu, su, Lv, sv, len(Lu) * su * .98 + len(Lv) * sv * .92 + 14)
    _, Lu, su, Lv, sv, top = en_iyi
    y = y0 + (y1 - y0 - top) / 2
    for s in Lu:
        if adim >= 1:
            golgeli(img, (540, y + su * .49), s, yazi("kalin", su), BEYAZ)
        y += su * .98
    y += 14
    for s in Lv:
        if adim >= 2:
            golgeli(img, (540, y + sv * .46), s, yazi("kalin", sv), SARI)
        y += sv * .92


def _foto_maske():
    k = 2
    m = Image.new("L", (W * k, (FOTO[3] - FOTO[1]) * k), 0)
    h = m.height
    ImageDraw.Draw(m).polygon([(0, 0), (m.width, 0), (m.width, h - 56 * k), (0, h)], fill=255)
    return m.resize((W, h // k), Image.LANCZOS)


FOTO_MASKE = _foto_maske()


def portre(foto):
    """Dikey kişi fotoğrafı: yüz etiket şeridinin altında kalmasın diye ortada küçültülür, yanlar aynı fotoğrafın bulanığı."""
    w, h = FOTO[2] - FOTO[0], FOTO[3] - FOTO[1]
    if foto.width / foto.height > 1.45:
        return foto
    pw = 600
    ph = pw * foto.height / foto.width
    gor = min(foto.height, foto.width * h / pw)             # gösterilen yükseklik (fotoğraf pikseli)
    y = (foto.height - gor) * .08
    img = foto_kirp(foto).filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * .45))
    d = ImageDraw.Draw(img)
    x = (w - pw) // 2
    d.rectangle([x - 6, 0, x + pw + 5, h], fill=KIRMIZI)
    img.paste(foto.resize((pw, min(h, int(ph))), Image.LANCZOS, box=(0, y, foto.width, y + gor)), (x, 0))
    return img


def foto_kirp(foto, zum=1.0):
    """Fotoğrafı alana doldurur; zum: yavaş yakınlaşma."""
    w, h = FOTO[2] - FOTO[0], FOTO[3] - FOTO[1]
    r = max(w / foto.width, h / foto.height) * zum
    kw, kh = w / r, h / r
    x = (foto.width - kw) / 2
    y = (foto.height - kh) * (.5 if foto.width / foto.height > 1.6 else .4)
    return foto.resize((w, h), Image.BILINEAR if zum != 1 else Image.LANCZOS, box=(x, y, x + kw, y + kh))


def haber(k, no, adet, foto=None, adim=2):
    """k: baslik, vurgu, etiket, kategori, etki, not_ (Arşiv fotoğrafı/Temsili), kunye. foto: alana göre kırpılmış resim.
    adim 0: yalnız fotoğraf ve etiket, 1: beyaz satırlar, 2: hepsi."""
    img = zemin(False).copy()
    d = ImageDraw.Draw(img)
    if foto is not None:
        img.paste(foto, FOTO[:2], FOTO_MASKE)
        golge = Image.new("L", (1, FOTO[3] - FOTO[1]), 0)      # etikete ve künyeye doğru karartma
        for y in range(golge.height):
            golge.putpixel((0, y), int(150 * max(0, (y - golge.height * .6) / (golge.height * .4))))
        img.paste((6, 4, 6), FOTO[:2], ImageChops.multiply(golge.resize(FOTO_MASKE.size), FOTO_MASKE))
    else:                                                       # fotoğraf yok: büyük kırmızı simge
        kat = Image.new("RGB", (W, FOTO[3] - FOTO[1]), (30, 3, 8))
        dk = ImageDraw.Draw(kat)
        for i in range(-10, 30):
            dk.line([(i * 90 + 200, 0), (i * 90, kat.height)], fill=(52, 5, 12), width=30)
        dk.ellipse([540 - 165, 70, 540 + 165, 400], fill=KIRMIZI, outline=(255, 120, 110), width=6)
        dk.text((540, 235), chr(SIMGE[konu_simge(k)]), font=yazi("simge", 210), fill=BEYAZ, anchor="mm")
        img.paste(kat, FOTO[:2], FOTO_MASKE)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(0, FOTO[3]), (W, FOTO[3] - 56)], fill=KIRMIZI + (255,), width=9)
    d.line([(0, FOTO[1]), (W, FOTO[1])], fill=KIRMIZI + (255,), width=6)
    # üst: ilerleme çizgileri, logo + ad, sayaç
    b = (SAG - SOL + 10) / adet
    for i in range(adet):
        d.rounded_rectangle([SOL + i * b, 246, SOL + (i + 1) * b - 10, 255], 4, fill=(255, 60, 60, 255) if i < no else (255, 255, 255, 60))
    logo_koy(img, SOL + 50, 325, 104)
    d = ImageDraw.Draw(img, "RGBA")
    _ad(d, SOL + 118, 325, yazi("egik", 60))
    t = f"{no}/{adet}"
    serit(d, SAG - 112, 292, SAG - 10, 358, KIRMIZI, 10)
    d.text((SAG - 62, 325), t, font=yazi("egik", 54), fill=BEYAZ, anchor="mm")
    if foto is not None and k.get("not_"):
        f = yazi("orta", 32)
        w = gen(k["not_"], f)
        d.rounded_rectangle([SAG - w - 28, FOTO[1] + 20, SAG, FOTO[1] + 66], 10, fill=(10, 10, 13, 205))
        d.text((SAG - 14 - w / 2, FOTO[1] + 43), k["not_"], font=f, fill=BEYAZ, anchor="mm")
    if foto is not None and k.get("kunye"):
        f = sigdir(k["kunye"], "orta", 560, 28, 18)
        w = gen(k["kunye"], f)
        d.rounded_rectangle([SOL, 822, SOL + w + 24, 864], 8, fill=(10, 10, 13, 190))
        d.text((SOL + 12, 843), k["kunye"], font=f, fill=BEYAZ, anchor="lm")
    # etiket şeridi (fotoğrafın eğik alt kenarına biner)
    f = sigdir(k["etiket"], "egik", 560, 88)
    w = gen(k["etiket"], f)
    y = 928
    for dy, u in ((-26, 150), (0, 200), (26, 150)):
        for s in (-1, 1):
            for j in range(u):
                X = 540 + s * (w / 2 + 40 + j)
                d.line([(X, y + dy - 2), (X, y + dy + 1)], fill=(255, 50, 50, int(230 * (1 - j / u))))
    serit(d, 540 - w / 2 - 44, y - 52, 540 + w / 2 + 44, y + 52, KIRMIZI, 14)
    d.line([(540 - w / 2 - 28, y - 52), (540 + w / 2 + 57, y - 52)], fill=(255, 130, 120, 255), width=3)
    golgeli(img, (540, y), k["etiket"], f, BEYAZ, golge=6)
    etki = ust(k.get("etki") or "")
    _manset(img, k["baslik"], k.get("vurgu"), 1000, 1338 if etki else 1412, adim)
    if etki and adim >= 2:
        d = ImageDraw.Draw(img)
        f = sigdir(etki, "kalin", 740, 46)
        w = gen(etki, f)
        serit(d, 540 - w / 2 - 30, 1352, 540 + w / 2 + 30, 1412, (240, 240, 243), 9)
        d.text((540, 1382), etki, font=f, fill=(140, 4, 16), anchor="mm")
    golgeli(img, (540, 1474), "DETAYLAR AÇIKLAMADA", yazi("egik", 84), BEYAZ, golge=8, kontur=6, kontur_renk=KIRMIZI)
    hesap(img, 1556)
    return img


def hesap(img, y, t=HESAP):
    d = ImageDraw.Draw(img)
    f = yazi("orta", 36)
    w = gen(t, f)
    d.rounded_rectangle([540 - w / 2 - 30, y - 28, 540 + w / 2 + 30, y + 28], 28, fill=(22, 24, 30), outline=(70, 72, 80), width=2)
    d.text((540, y - 1), t, font=f, fill=BEYAZ, anchor="mm")


def kapanis():
    img = zemin(True).copy()
    logo_koy(img, 540, 500, 400)
    golgeli(img, (540, 815), "HABERLERİN DETAYLARI", yazi("egik", 100), BEYAZ)
    d = ImageDraw.Draw(img)
    serit(d, 160, 890, 920, 1050, KIRMIZI, 22)
    golgeli(img, (540, 970), "AÇIKLAMADA", yazi("egik", 156), BEYAZ, golge=6)
    for i in range(3):
        d.text((540, 1115 + i * 58), chr(SIMGE["asagi"]), font=yazi("simge", 78), fill=(SARI, KIRMIZI, SARI)[i], anchor="mm")
    golgeli(img, (540, 1345), "GÜNDEMİ KAÇIRMA", yazi("egik", 92), BEYAZ)
    golgeli(img, (540, 1440), "TAKİP ET", yazi("egik", 104), SARI)
    hesap(img, 1540)
    return img


def dilim(img):
    """9:16 karttan 4:5 Instagram slaytı (Reels paylaşılamazsa yedek karusel)."""
    return img.crop((0, 240, W, 1590))
