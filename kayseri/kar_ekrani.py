"""Kayseri ortak Reels'inin "Kar ekranı" tasarımı (1 Oca 2027, Serdar'ın seçimi): buz mavisi zemin, Erciyes, kar.

Sahneler: 1) ilk karede dev ilçe adı + olay   2) varsa gerçek fotoğraf   3) bilgiler kart kart gelir   4) yorum sorusu.
Soru yapay zekâya yazdırılmaz: konuya göre sabit listeden seçilir; kaza, ölüm, suç haberinde soru sorulmaz.
Eski kırmızı tasarıma dönmek için: kayseri/ayar.json içine "tasarim": "kirmizi".
"""
import math
import os
import random
import re
import subprocess
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from kayseri import kart

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BEYAZ = (255, 255, 255)
LACI, BUZ, AL = (14, 30, 64), (214, 233, 250), (224, 28, 44)
M9, M7 = "900", "700"
ILCELER = ("Melikgazi Kocasinan Talas Develi Yahyalı Bünyan İncesu Pınarbaşı Tomarza Yeşilhisar Hacılar Sarıoğlan Sarız "
           "Akkışla Felahiye Özvatan Erciyes").split()


# ---------------------------------------------------------------- metin seçimleri (ekrandan bağımsız)
def _sade(t):
    return str(t).replace("I", "ı").replace("İ", "i").lower()


def ilce(k):
    """Dev yazılacak yer adı: kartta, yoksa başlık ve özette geçen ilk ilçe; hiçbiri yoksa KAYSERİ."""
    for metin in (f"{k.get('ust', '')} {k.get('vurgu', '')} {' '.join(map(str, k.get('yaprak') or []))}", str(k.get("baslik", "")), str(k.get("ozet", ""))):
        yer = [(m.start(), ad) for ad in ILCELER for m in [re.search(r"\b" + _sade(ad), _sade(metin))] if m]
        if yer:
            return min(yer)[1]
    return "Kayseri"


def _olay(k, yer):
    """İlk sahnedeki olay cümlesi: üst başlıktan ilçe adı atılır ("Tomarza'da yol kapandı" -> "yol kapandı")."""
    ust = str(k["ust"]).strip()
    m = re.match(re.escape(_sade(yer)) + r"['’](?:da|de|ta|te|nda|nde)\s+", _sade(ust))
    if m and len(ust[m.end():]) >= 4:
        return ust[m.end():], str(k["vurgu"])
    return ust, str(k["vurgu"])


_AGIR = re.compile(r"\b(?:kaza(?!n)|yaral|öld|ölü(?!m)|ölen|ölüm|vefat|hayatını|yangın|cinayet|bıçak|silah|kavga|gözalt|tutukl|şüpheli|operasyon|uyuşturucu|"
                   r"çarp(?!ıcı)|devril|takla|çığ\b|göçük|patla|saldır|darp|tehdit|hırsız|polis\b|polisler|jandarma|cenaze|şehit|deprem|intihar|taciz|istismar|dolandır|kayıp|boğul|zehirlen|mahkeme|dava)")
_KONU = [(re.compile(r"\belektrik|su kesinti|doğalgaz|\bkesinti"), ["SİZİN MAHALLEDE", "DURUM NE?"]),
         (re.compile(r"\bkar\b|kar yağışı|\btipi|buzlanma|\bbuz\b|yol kapa|\byollar|trafiğe kapa|ulaşıma kapa"), ["SİZİN YOLDA", "DURUM NE?"]),
         (re.compile(r"kayserispor|\btransfer|\bmaç|teknik direktör|\blig"), ["SİZCE SEZON", "NASIL GEÇER?"]),
         (re.compile(r"\botobüs|\btramvay|\bulaşım|\bsefer"), ["SİZİN HATTA", "DURUM NE?"]),
         (re.compile(r"\bkurs|başvuru|etkinlik|festival|ücretsiz|\bsergi|\bkonser"), ["KİMİN İŞİNE", "YARAR?"])]


def soru(k):
    """Yorum sorusu (2 satır) ya da None."""
    metin = _sade(" ".join([str(k.get(a, "")) for a in ("ust", "vurgu", "baslik", "ozet", "ses")]
                           + [str(v) for m in k.get("maddeler") or [] for v in m.values()]))
    if _AGIR.search(metin):
        return None
    return next((s for d, s in _KONU if d.search(metin)), ["SİZ NE", "DÜŞÜNÜYORSUNUZ?"])


def _cumle(s):
    """"SİZİN YOLDA / DURUM NE?" -> "Sizin yolda durum ne?"."""
    t = _sade(" ".join(s))
    return ("İ" if t[0] == "i" else t[0].upper()) + t[1:]


def soru_ekle(metin, k):
    """Açıklamaya yorum sorusunu ortaklık satırının üstüne ekler."""
    s = soru(k)
    if not s or "🤝" not in metin:
        return metin
    return metin.replace("🤝", f"💬 {_cumle(s)} Yoruma yazın 👇\n\n🤝", 1)[:2200]


def kar_var(k):
    return k["tarih"].month in (12, 1, 2) or bool(re.search(r"\bkar\b|kar yağışı|tipi", _sade(f"{k.get('baslik', '')} {k.get('ozet', '')}")))


# ---------------------------------------------------------------- çizim
@lru_cache(None)
def F(agirlik, boy):
    return ImageFont.truetype(os.path.join(HERE, "fonts", f"Montserrat_{agirlik}.ttf"), boy)


_d = ImageDraw.Draw(Image.new("L", (4, 4)))


def temiz(t):
    return str(t).replace("‑", "-")          # bölünmez tire yazı tipinde yok


def BUYUK(t):
    return kart.ust(temiz(t))


def sig(t, agirlik, en, boy, alt=28):
    while boy > alt and _d.textlength(t, font=F(agirlik, boy)) > en:
        boy -= 2
    return F(agirlik, boy)


def bol(t, agirlik, en, boy, satir):
    """Metni en çok `satir` satıra dengeli böler; en büyük okunan boyu seçer: (satırlar, font)."""
    k, en_iyi = t.split(), None
    for n in range(1, min(satir, len(k)) + 1):
        if n == 1:
            bolmeler = [[" ".join(k)]]
        elif n == 2:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:])] for i in range(1, len(k))]
        else:
            bolmeler = [[" ".join(k[:i]), " ".join(k[i:j]), " ".join(k[j:])] for i in range(1, len(k)) for j in range(i + 1, len(k))]
        L = min(bolmeler, key=lambda b: max(_d.textlength(x, font=F(agirlik, 100)) for x in b))
        s = boy
        while s > 30 and max(_d.textlength(x, font=F(agirlik, s)) for x in L) > en:
            s -= 2
        if en_iyi is None or s > en_iyi[1] * 1.15:
            en_iyi = (L, s)
    return en_iyi[0], F(agirlik, en_iyi[1])


def yaz(d, xy, t, f, renk, anchor="mm"):
    d.text(xy, t, font=f, fill=renk, anchor=anchor)


def zipla(x):
    x = max(0.0, min(1.0, x))
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def olcekli(taban, katman, olcek, cx, cy):
    if abs(olcek - 1) > .005:
        k = katman.resize((max(1, int(W * olcek)), max(1, int(H * olcek))), Image.BILINEAR)
        x, y = int(cx - cx * olcek), int(cy - cy * olcek)
    else:
        k, x, y = katman, 0, 0
    taban.paste(k, (x, y), k)


def kar(img, t):
    r = random.Random(38)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(170):
        x, y, b, hiz = r.uniform(0, W), r.uniform(0, H), r.uniform(3, 11), r.uniform(90, 300)
        yy = (y + t * hiz) % H
        xx = (x + math.sin(t * 1.3 + y) * 26 + t * hiz * .28) % W
        d.ellipse([xx, yy, xx + b, yy + b], fill=(255, 255, 255, int(235 * (b / 11))))


@lru_cache(None)
def zemin():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        o = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * o) for a, b in zip((120, 170, 225), BUZ)))
    d.polygon([(0, 1700), (260, 1500), (430, 1560), (620, 1330), (720, 1420), (790, 1390), (1080, 1640), (1080, H), (0, H)], fill=(96, 128, 172))
    d.polygon([(620, 1330), (720, 1420), (790, 1390), (900, 1485), (800, 1465), (735, 1510), (660, 1440), (560, 1405)], fill=(245, 250, 255))
    d.polygon([(0, 1780), (330, 1640), (700, 1760), (1080, 1660), (1080, H), (0, H)], fill=(240, 247, 255))
    return img


def _taban(k, t):
    img = zemin().copy()
    if kar_var(k):
        kar(img, t)                                   # kar yazıların arkasında kalır
    kart.logo_koy(img, 540, 330, 170)
    return img


def _imza(img):
    d = ImageDraw.Draw(img, "RGBA")
    w = _d.textlength(kart.SAYFA, font=F(M7, 38))
    d.rounded_rectangle([540 - w / 2 - 30, 1515, 540 + w / 2 + 30, 1583], 34, fill=(255, 255, 255, 235))
    yaz(d, (540, 1549), kart.SAYFA, F(M7, 38), LACI)
    return img


def _serit(d, y, t, renk):
    f = sig(t, M9, 840, 56)
    w = _d.textlength(t, font=f)
    d.rounded_rectangle([540 - w / 2 - 50, y - 60, 540 + w / 2 + 50, y + 60], 60, fill=renk)
    yaz(d, (540, y + 1), t, f, BEYAZ)


def manset(k, etiket, p, t):
    """1. sahne: dev ilçe adı, altında olay."""
    img = _taban(k, t)
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(kat)
    yer = ilce(k)
    _serit(c, 520, etiket, AL)
    yaz(c, (540, 700), BUYUK(yer), sig(BUYUK(yer), M9, 980, 220), LACI)
    a, b = _olay(k, yer)
    L, f = bol(BUYUK(a), M9, 950, 170, 3)
    y = 820
    for s in L:
        yaz(c, (540, y + f.size * .56), s, f, AL)
        y += f.size * 1.08
    L2, f2 = bol(BUYUK(b), M9, 900, 84, 2)
    y += 30
    for s in L2:
        yaz(c, (540, y + f2.size * .56), s, f2, LACI)
        y += f2.size * 1.15
    olcekli(img, kat, .88 + .12 * zipla(p * 4), 540, 900)
    return _imza(img)


def foto_sahne(k, f, etiket, p, t):
    img = _taban(k, t)
    d = ImageDraw.Draw(img, "RGBA")
    yer = BUYUK(ilce(k))
    _serit(d, 520, yer, LACI)
    d.rounded_rectangle([60, 610, 1020, 1190], 40, fill=BEYAZ)
    kutu = kart._foto_kutu(f["dosya"], 920, 540)
    dk = ImageDraw.Draw(kutu, "RGBA")
    dk.rectangle([0, 494, 920, 540], fill=(0, 0, 0, 165))
    yaz(dk, (20, 517), "ARŞİV FOTOĞRAFI", F(M9, 24), (255, 214, 80), "lm")
    yaz(dk, (900, 517), temiz(f["kart"]), sig(temiz(f["kart"]), M7, 520, 24, 16), (235, 235, 238), "rm")
    maske = Image.new("L", kutu.size, 0)
    ImageDraw.Draw(maske).rounded_rectangle([0, 0, 919, 539], 28, fill=255)
    img.paste(kutu, (80, 630), maske)
    L, fy = bol(BUYUK(f"{k['ust']}: {k['vurgu']}"), M9, 960, 74, 3)
    y = 1230
    for s in L:
        yaz(d, (540, y + fy.size * .56), s, fy, LACI)
        y += fy.size * 1.14
    return _imza(img)


def _kart_ciz(c, y, m, x):
    satirlar = [(BUYUK(m.get(a) or ""), renk) for a, renk in (("ust", LACI), ("vurgu", AL), ("alt", LACI)) if m.get(a)]
    yuk = 60 + 70 * len(satirlar)
    c.rounded_rectangle([x, y + 12, x + 940, y + yuk + 12], 44, fill=(20, 40, 80, 60))
    c.rounded_rectangle([x, y, x + 940, y + yuk], 44, fill=(255, 255, 255, 247))
    c.rounded_rectangle([x, y, x + 26, y + yuk], 13, fill=AL)
    for i, (s, renk) in enumerate(satirlar):
        yaz(c, (x + 70, y + 66 + i * 70), s, sig(s, M9, 830, 60), renk, "lm")
    return yuk


def bilgiler(k, adim, p, t):
    """3. sahne: ilk `adim` bilgi kartı; sonuncusu sağdan kayarak gelir."""
    img = _taban(k, t)
    d = ImageDraw.Draw(img, "RGBA")
    _serit(d, 500, f"{BUYUK(ilce(k))}  |  {k['tarih'].day} {kart.AYLAR[k['tarih'].month - 1]}", LACI)
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(kat)
    y = 600
    for i, m in enumerate(k["maddeler"][:adim]):
        q = 1 if i < adim - 1 else zipla(p)
        y += _kart_ciz(c, y, m, 70 + int((1 - q) * 1100)) + 26
    img.paste(kat, (0, 0), kat)
    return _imza(img)


def kapanis(k, p, t):
    """4. sahne: yorum sorusu; ağır haberde yalnız takip çağrısı."""
    img = _taban(k, t)
    s = soru(k)
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c = ImageDraw.Draw(kat)
    c.rounded_rectangle([70, 560, 1010, 1060], 70, fill=LACI)
    c.polygon([(220, 1050), (360, 1050), (200, 1170)], fill=LACI)
    satirlar = s or ["GELİŞMELER İÇİN", "TAKİPTE KALIN"]
    f = min((sig(x, M9, 850, 110) for x in satirlar), key=lambda y: y.size)       # iki satır aynı boyda
    for i, satir in enumerate(satirlar):
        yaz(c, (540, 720 + i * 180), satir, f, BEYAZ)
    olcekli(img, kat, .7 + .3 * zipla(p * 3), 540, 830)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([290, 1190, 1010, 1340], 70, fill=AL)
    yazi_ = "YORUMA YAZ" if s else "DETAY AÇIKLAMADA"
    yaz(d, (650, 1266), yazi_, sig(yazi_, M9, 640, 64), BEYAZ)
    yaz(d, (540, 1430), kart.BIZ_LINK, F(M7, 40), LACI)
    return _imza(img)


# ---------------------------------------------------------------- video
def uret(k, out, etiket="SON DAKİKA", cizim=None):
    """video.uret ile aynı sözleşme: mp4 + yanında _kapak.jpg. Dönüş: (video, kapak).
    cizim: sahneleri çizen modül (ör. siren); verilmezse kar ekranı."""
    import sys

    import bot
    c = cizim or sys.modules[__name__]
    manset, foto_sahne, bilgiler, kapanis = c.manset, c.foto_sahne, c.bilgiler, c.kapanis
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    s = soru(k)
    son = f"{_cumle(s)} Yoruma yazın." if s else "Haberin detayları açıklamada. Gelişmeler için takipte kalın."
    sesler = bot.seslendir([temiz(k["ses"]), son])
    ana, son_sn = (sesler[0][1], sesler[1][1]) if sesler else (max(9.0, len(k["ses"].split()) / 2.6), 3.2)
    n = min(3, len(k["maddeler"]))
    fotolar = k.get("fotolar") or []
    acilis = 2.4
    foto_sn = 3.0 * len(fotolar)
    bilgi_sn = max(ana - acilis - foto_sn + 1.0, 2.0 * n + 1.2)
    paylar = [1.0] * n
    paylar[-1] = 1.8                                          # son kart gelince hepsi okunur
    sahneler = [(acilis, lambda p, t: manset(k, etiket, p, t))]
    sahneler += [(3.0, lambda p, t, f=f: foto_sahne(k, f, etiket, p, t)) for f in fotolar]
    sahneler += [(bilgi_sn * paylar[i] / sum(paylar), lambda p, t, a=i + 1, sure=bilgi_sn * paylar[i] / sum(paylar): bilgiler(k, a, p * sure / .45, t))
                 for i in range(n)]
    kapanis_sn = son_sn + 0.9
    sahneler.append((kapanis_sn, lambda p, t: kapanis(k, p, t)))
    toplam = sum(x for x, _ in sahneler)
    kapak = os.path.splitext(out)[0] + "_kapak.jpg"
    manset(k, etiket, 1.0, 1.0).save(kapak, "JPEG", quality=93)      # kapak: dev ilçe adı
    muzik, filtre = bot._ses(toplam)
    cmd = [bot._ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-"] + muzik
    if sesler:
        t2 = int((toplam - kapanis_sn + 0.25) * 1000)
        cmd += ["-i", sesler[0][0], "-i", sesler[1][0]]
        fc = (f"[1:a]volume=0.16,aformat=channel_layouts=stereo[m];[2:a]aformat=channel_layouts=stereo,volume=1.6,adelay=300|300[a1];"
              f"[3:a]aformat=channel_layouts=stereo,volume=1.6,adelay={t2}|{t2}[a2];[m][a1][a2]amix=inputs=3:normalize=0:duration=first,{filtre}[a]")
    else:
        fc = f"[1:a]{filtre}[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v:0", "-map", "[a]", "-t", f"{toplam:.2f}", "-vf", "scale=in_range=pc:out_range=tv", "-r", "30",
            "-color_range", "tv", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high", "-maxrate", "10M", "-bufsize", "20M",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import io
    sahne, bas = 0, 0.0
    for i in range(int(toplam * FPS)):
        t = i / FPS
        while sahne < len(sahneler) - 1 and t >= bas + sahneler[sahne][0]:
            bas += sahneler[sahne][0]
            sahne += 1
        sure, ciz = sahneler[sahne]
        b = io.BytesIO()
        ciz(min(1.0, (t - bas) / sure), t).save(b, "JPEG", quality=95, subsampling=0)
        p.stdin.write(b.getvalue())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("video birleştirilemedi")
    print(f"[kayseri] video hazır ({c.__name__.split('.')[-1]}): {toplam:.1f} sn, {os.path.getsize(out) // 1024} KB, ses {'var' if sesler else 'yok'}")
    return out, kapak
