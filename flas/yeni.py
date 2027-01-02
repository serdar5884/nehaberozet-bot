"""Gün içi Reels'in yeni tasarımı (1 Oca 2027): soru kancalı açılış + tam ekran fotoğraflı, kelime kelime akan manşet.

Açılış: beyaz zeminde kısa soru ("BENZİNE NE OLDU?"), altından ilk haberin fotoğrafı açılır, cevap sarı kutuda gelir.
Haber sahnesi: fotoğraf tüm ekran (yavaş yakınlaşma), altı karartılır; manşet kelime kelime belirir, vurgu kelimeleri
sarı kutuda. Önemli yazılar x 90-990, y 200-1620 arasında (Instagram düğmeleri ve ızgara kırpması dışında).
"""
import math
import re

from PIL import Image, ImageDraw, ImageFilter

from flas import kart

W, H = kart.W, kart.H
SIYAH, KIRMIZI, SARI, BEYAZ = kart.SIYAH, kart.KIRMIZI, kart.SARI, kart.BEYAZ
EN = 900                      # manşet satır genişliği
ARA = 22                      # kelimeler arası boşluk
ADIM = 6                      # kare: bir kelimenin belirme aralığı
BUYU = 7                      # kare: bir kelimenin büyüyüp oturma süresi


def _ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def _pop(t):
    t = max(0.0, min(1.0, t))
    return 1 + .16 * math.sin(t * math.pi) * (1 - t)


def _karart():
    g = Image.new("L", (1, H))
    for y in range(H):
        a = 150 if y < 380 else 150 * max(0, 1 - (y - 380) / 340) if y < 720 else 0      # üst bant okunur kalsın
        if y > 760:
            a = max(a, 250 * min(1, ((y - 760) / 620)) ** 1.15)
        g.putpixel((0, y), int(a))
    return g.resize((W, H))


KARART = _karart()


def _doldur(foto, zum=1.0):
    r = max(W / foto.width, H / foto.height) * zum
    kw, kh = W / r, H / r
    x = (foto.width - kw) / 2
    y = (foto.height - kh) * .4
    return foto.resize((W, H), Image.BILINEAR if zum != 1 else Image.LANCZOS, box=(x, y, x + kw, y + kh))


def _arka(foto):
    """Dikey olmayan fotoğrafta üst kısım net, kenarlar aynı fotoğrafın bulanığı olmasın diye tam ekrana doldurulur;
    çok yatay fotoğrafta (kırpınca çok kayıp olur) ortada net şerit, arkası bulanık."""
    if foto.width / foto.height > 1.9:
        arka = _doldur(foto).filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * .5))
        h = int(W / foto.width * foto.height)
        arka.paste(foto.resize((W, h), Image.LANCZOS), (0, 470 - h // 2 + 80))
        return arka, False
    return None, True


def _simgeli():
    img = Image.new("RGB", (W, H), (30, 3, 8))
    d = ImageDraw.Draw(img)
    for i in range(-20, 40):
        d.line([(i * 90 + 500, 0), (i * 90, H)], fill=(52, 5, 12), width=30)
    return img


def _kelime(w, f, vurgu):
    tw = kart.gen(w, f)
    asc, desc = f.getmetrics()
    px, py = (18, 2) if vurgu else (6, 2)
    img = Image.new("RGBA", (int(tw + 2 * px + 16), asc + desc + 2 * py + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if vurgu:
        d.rounded_rectangle((8, 8, img.width - 9, img.height - 9), 12, fill=SARI)
        d.text((img.width / 2, img.height / 2), w, font=f, fill=SIYAH, anchor="mm")
    else:
        d.text((img.width / 2 + 4, img.height / 2 + 5), w, font=f, fill=(0, 0, 0, 170), anchor="mm")
        d.text((img.width / 2, img.height / 2), w, font=f, fill=BEYAZ, anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    return img


def _dizilim(baslik, vurgu, y0=1010, y1=1460):
    """Manşeti kelimelere böler, satırlara dizer: [(kelime resmi, cx, cy), ...]. Vurgu kelimeleri sarı kutulu."""
    u, v = kart.ayir(kart.ust(baslik), kart.ust(vurgu or ""))
    kel = [(w, False) for w in u.split()] + [(w, True) for w in v.split()]
    for boy in range(150, 60, -6):
        f = kart.yazi("egik", boy)
        satir, gen = [[]], 0
        for w, vu in kel:
            g = kart.gen(w, f) + (36 if vu else 12)
            if satir[-1] and gen + ARA + g > EN:
                satir.append([])
                gen = 0
            satir[-1].append((w, vu))
            gen += (ARA if gen else 0) + g
        yuk = boy * 1.12
        if len(satir) <= 4 and len(satir) * yuk <= y1 - y0 and all(sum(kart.gen(w, f) + (36 if vu else 12) for w, vu in s) + ARA * (len(s) - 1) <= EN for s in satir):
            break
    out = []
    y = y0 + (y1 - y0 - len(satir) * yuk) / 2 + yuk / 2
    for s in satir:
        resimler = [_kelime(w, f, vu) for w, vu in s]
        top = sum(r.width - 16 for r in resimler) + ARA * (len(resimler) - 1)
        x = W / 2 - top / 2
        for r in resimler:
            out.append((r, x + (r.width - 16) / 2, y))
            x += r.width - 16 + ARA
        y += yuk
    return out


def _koy(img, k, cx, cy, olcek=1.0, alfa=1.0):
    if alfa <= 0:
        return
    if olcek != 1.0:
        k = k.resize((max(1, int(k.width * olcek)), max(1, int(k.height * olcek))), Image.BILINEAR)
    if alfa < 1:
        k = k.copy()
        k.putalpha(k.split()[3].point(lambda v: int(v * alfa)))
    img.alpha_composite(k, (int(cx - k.width / 2), int(cy - k.height / 2)))


def _etiket(metin, renk=KIRMIZI, boy=66):
    f = kart.yazi("egik", boy)
    w = kart.gen(metin, f)
    img = Image.new("RGBA", (int(w + 110), boy + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    kart.serit(d, 30, 4, img.width - 30, img.height - 4, renk, 16)
    d.text((img.width / 2, img.height / 2), metin, font=f, fill=BEYAZ, anchor="mm")
    return img


def _ust(img, no, adet):
    d = ImageDraw.Draw(img, "RGBA")
    b = (kart.SAG - kart.SOL + 10) / adet
    for i in range(adet):
        d.rounded_rectangle([kart.SOL + i * b, 216, kart.SOL + (i + 1) * b - 10, 225], 4,
                            fill=(255, 60, 60, 255) if i < no else (255, 255, 255, 90))
    kart.logo_koy(img, kart.SOL + 46, 296, 96)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((kart.SOL + 110, 296), "NEHABERÖZET", font=kart.yazi("egik", 56), fill=SARI, anchor="lm")
    t = f"{no}/{adet}"
    kart.serit(d, kart.SAG - 112, 264, kart.SAG - 10, 328, KIRMIZI, 10)
    d.text((kart.SAG - 62, 296), t, font=kart.yazi("egik", 50), fill=BEYAZ, anchor="mm")


class Sahne:
    """Bir haberin tam ekran sahnesi; sahne(i) i. kareyi verir, son() bitmiş kareyi (kapak) verir."""

    def __init__(self, k, no, adet, kare, hazir=False):
        self.kare = max(1, kare)
        self.hazir = hazir          # ilk sahne: manşet ilk karede tam görünsün (akışta boş kare görünmesin)
        foto = k.get("_foto")
        self.foto, self.arka, self.zum = None, None, False
        if foto is not None:
            arka, zum = _arka(foto)
            self.foto, self.arka, self.zum = foto, arka, zum
        self.duz = _simgeli() if foto is None else None
        ust = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _ust(ust, no, adet)
        d = ImageDraw.Draw(ust, "RGBA")
        if foto is None:
            d.ellipse([540 - 170, 480, 540 + 170, 820], fill=KIRMIZI, outline=(255, 120, 110), width=6)
            d.text((540, 650), chr(kart.SIMGE[kart.konu_simge(k)]), font=kart.yazi("simge", 210), fill=BEYAZ, anchor="mm")
        if foto is not None and k.get("not_"):
            f = kart.yazi("orta", 32)
            w = kart.gen(k["not_"], f)
            d.rounded_rectangle([kart.SAG - w - 28, 360, kart.SAG, 406], 10, fill=(10, 10, 13, 205))
            d.text((kart.SAG - 14 - w / 2, 383), k["not_"], font=f, fill=BEYAZ, anchor="mm")
        if foto is not None and k.get("kunye"):
            f = kart.sigdir(k["kunye"], "orta", 700, 26, 18)
            d.text((540, 1700), k["kunye"], font=f, fill=(200, 200, 205), anchor="mm")
        self.ust = ust
        self.etiket = _etiket(k["etiket"], SARI if False else KIRMIZI)
        self.kelimeler = _dizilim(k["baslik"], k.get("vurgu"))
        etki = kart.ust(k.get("etki") or "")
        self.etki = _etiket(etki, (30, 30, 36), 44) if etki else None
        self.detay = Image.new("RGBA", (W, 110), (0, 0, 0, 0))
        dd = ImageDraw.Draw(self.detay)
        dd.text((540, 40), "DETAYLAR AÇIKLAMADA", font=kart.yazi("egik", 64), fill=BEYAZ, anchor="mm",
                stroke_width=5, stroke_fill=KIRMIZI)
        dd.text((540, 96), chr(kart.SIMGE["asagi"]), font=kart.yazi("simge", 44), fill=SARI, anchor="mm")

    def _zemin(self, i):
        if self.duz is not None:
            img = self.duz.copy()
        elif self.arka is not None:
            img = self.arka.copy()
        else:
            img = _doldur(self.foto, 1 + .08 * (i + 1) / self.kare)
        img.paste(SIYAH, (0, 0), KARART)
        return img.convert("RGBA")

    def __call__(self, i, bitmis=False):
        img = self._zemin(i)
        img.alpha_composite(self.ust)
        t = 99 if bitmis or self.hazir else i
        _koy(img, self.etiket, W / 2, 900, _pop((t - 2) / 8), _ease((t - 2) / 5))
        for j, (r, cx, cy) in enumerate(self.kelimeler):
            tt = (t - 8 - j * ADIM) / BUYU
            _koy(img, r, cx, cy + 30 * (1 - _ease(tt)), _pop(tt), _ease(tt))
        son = 8 + len(self.kelimeler) * ADIM + BUYU
        if self.etki is not None:
            _koy(img, self.etki, W / 2, 1520, 1, _ease((t - son) / 6))
        _koy(img, self.detay, W / 2, 1600 if self.etki is not None else 1540, 1, _ease((t - son - 4) / 6))
        return img.convert("RGB")

    def son(self):
        return self(self.kare - 1, bitmis=True)


def soru_temiz(s):
    s = re.sub(r"\s+", " ", str(s or "")).strip(" .!")
    if not s.endswith("?"):
        s = s.rstrip("?") + "?"
    return s if 6 <= len(s) <= 38 else ""


class Acilis:
    """Beyaz zeminde soru, altından ilk haberin fotoğrafı açılır, cevap (kanca) sarı kutuda."""

    def __init__(self, soru, cevap, k, kare):
        self.kare = max(1, kare)
        s = kart.ust(soru)
        self.satir = kart.satirla(s, kart.yazi("egik", 150), 900)
        boy = 150
        while boy > 80 and (len(self.satir) > 2 or max(kart.gen(x, kart.yazi("egik", boy)) for x in self.satir) > 900):
            boy -= 6
            self.satir = kart.satirla(s, kart.yazi("egik", boy), 900)
        self.boy = boy
        foto = k.get("_foto")
        if foto is not None:
            r = max(W / foto.width, 880 / foto.height)
            kw, kh = W / r, 880 / r
            x, y = (foto.width - kw) / 2, (foto.height - kh) * .4
            self.foto = foto.resize((W, 880), Image.LANCZOS, box=(x, y, x + kw, y + kh))
        else:
            self.foto = _simgeli().crop((0, 0, W, 880))
            d = ImageDraw.Draw(self.foto)
            d.ellipse([540 - 160, 280, 540 + 160, 600], fill=KIRMIZI)
            d.text((540, 440), chr(kart.SIMGE[kart.konu_simge(k)]), font=kart.yazi("simge", 200), fill=BEYAZ, anchor="mm")
        c = kart.ust(cevap)
        f = kart.sigdir(c, "egik", 860, 100, 50)
        w = kart.gen(c, f)
        self.cevap = Image.new("RGBA", (int(w + 70), f.size + 50), (0, 0, 0, 0))
        d = ImageDraw.Draw(self.cevap)
        d.rounded_rectangle((0, 0, self.cevap.width - 1, self.cevap.height - 1), 16, fill=SARI, outline=SIYAH, width=4)
        d.text((self.cevap.width / 2, self.cevap.height / 2), c, font=f, fill=SIYAH, anchor="mm")
        self.yazi = []
        for j, x in enumerate(self.satir):
            f = kart.yazi("egik", self.boy)
            r = Image.new("RGBA", (int(kart.gen(x, f) + 20), int(self.boy * 1.25)), (0, 0, 0, 0))
            ImageDraw.Draw(r).text((r.width / 2, r.height / 2), x, font=f, fill=KIRMIZI if j == len(self.satir) - 1 else SIYAH, anchor="mm")
            self.yazi.append(r)

    def __call__(self, i):
        img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        kart.logo_koy(img, 540, 250, 120)
        n = len(self.yazi)
        for j, r in enumerate(self.yazi):
            cy = 530 + (j - (n - 1) / 2) * self.boy * 1.02
            _koy(img, r, W / 2, cy, _pop((i - j * 5) / 8), _ease((i - j * 5) / 5))
        acil = _ease((i - self.kare * .35) / (self.kare * .3))
        if acil > 0:
            h = int(880 * acil)
            img.paste(self.foto.crop((0, 880 - h, W, 880)), (0, 770 + 880 - h))
            ImageDraw.Draw(img).rectangle((0, 760, W, 772), fill=KIRMIZI)
        tc = (i - self.kare * .62) / 7
        _koy(img, self.cevap, W / 2, 1540, _pop(tc), _ease(tc))
        return img.convert("RGB")
