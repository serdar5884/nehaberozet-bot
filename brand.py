"""
NeHaberÖzet — marka görselleri
Logo, X kapak (banner) ve her gün tarihli "Günün Özeti" kartını üretir.

    python brand.py   -> gorseller/ klasörüne logo.png, kapak.png, ornek_kart.png yazar
"""
import os
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "fonts", "Nunito.ttf")   # yuvarlak hatlı, Türkçe tam destek
OUT_DIR = os.path.join(BASE, "gorseller")

NAME = "NeHaberÖzet"
HANDLE = "@nehaberozet"

# Renk paleti: sarı zemin, siyah yazı, kırmızı vurgu
BG = (255, 224, 80)
BG_2 = (248, 210, 52)
INK = (24, 22, 20)
ACCENT = (226, 35, 40)
WHITE = (255, 255, 255)
MUTED = (88, 70, 10)

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def font(weight, size):
    """weight: Black, ExtraBold, Bold, SemiBold, Regular ..."""
    f = ImageFont.truetype(FONT_PATH, size)
    f.set_variation_by_name(weight)
    return f


def bubble(size, fill=INK, line=BG, dot=ACCENT):
    """Yuvarlak konuşma balonu + haber satırları + kırmızı bildirim noktası."""
    s = 4
    W = size * s
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = int(W * .06), int(W * .14), int(W * .90), int(W * .74)
    d.rounded_rectangle([x0, y0, x1, y1], int(W * .17), fill=fill)
    # kuyruk
    d.polygon([(int(W * .22), y1 - 10), (int(W * .44), y1 - 10), (int(W * .16), int(W * .93))], fill=fill)
    # haber satırları
    lh = int(W * .055)
    for i, frac in enumerate([.56, .42, .50]):
        ly = int(W * (.30 + i * .13))
        lx = int(W * .19)
        d.rounded_rectangle([lx, ly, lx + int(W * frac), ly + lh], lh // 2, fill=line)
    # bildirim noktası
    cr = int(W * .12)
    cx, cy = int(W * .86), int(W * .16)
    d.ellipse([cx - cr - 4 * s, cy - cr - 4 * s, cx + cr + 4 * s, cy + cr + 4 * s], fill=BG)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=dot)
    return img.resize((size, size), Image.LANCZOS)


def draw_name(d, x, y, size, center_w=None):
    """'Ne' kırmızı, 'Haber' siyah, 'Özet' kırmızı."""
    f = font("Black", size)
    parts = [("Ne", ACCENT), ("Haber", INK), ("Özet", ACCENT)]
    total = sum(d.textlength(p, font=f) for p, _ in parts)
    if center_w is not None:
        x = (center_w - total) / 2
    for p, c in parts:
        d.text((x, y), p, font=f, fill=c)
        x += d.textlength(p, font=f)


def fit_size(d, text, weight, max_w, start):
    """Metin max_w genişliğe sığana kadar font boyutunu küçültür."""
    s = start
    while s > 10 and d.textlength(text, font=font(weight, s)) > max_w:
        s -= 1
    return s


def make_logo(path, size=800, circle_preview=None):
    """X profil fotoğrafını daire olarak kırpar; her şey iç dairenin içinde kalır."""
    img = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(img)
    b = bubble(int(size * .46))
    img.paste(b, ((size - b.width) // 2, int(size * .12)), b)
    # isim: dairenin bu yükseklikteki genişliğinin %80'ine sığdır
    name_size = fit_size(d, NAME, "Black", size * .68, int(size * .13))
    draw_name(d, 0, size * .58, name_size, center_w=size)
    t2 = "GÜNÜN HABERLERİ · KISACA"
    s2 = fit_size(d, t2, "ExtraBold", size * .50, int(size * .045))
    f2 = font("ExtraBold", s2)
    d.text(((size - d.textlength(t2, font=f2)) / 2, size * .74), t2, font=f2, fill=MUTED)
    img.save(path)
    if circle_preview:  # X'te nasıl görüneceğinin önizlemesi
        mask = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, size * 4, size * 4], fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask.resize((size, size), Image.LANCZOS))
        out.save(circle_preview)


def make_banner(path):
    W, H = 1500, 500
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for (x, y, s) in [(1160, -40, 380), (1330, 250, 260), (990, 300, 220)]:
        c = bubble(s, fill=BG_2, line=BG, dot=BG_2)
        img.paste(c, (x, y), c)
    x = 430
    d.text((x, 92), "TÜRKİYE  ·  DÜNYA  ·  EKONOMİ  ·  SPOR", font=font("ExtraBold", 26), fill=ACCENT)
    d.text((x, 132), "Ne haber?", font=font("Black", 104), fill=INK)
    d.text((x, 245), "Kısaca özetledik.", font=font("Black", 80), fill=ACCENT)
    d.text((x, 362), "Gün içinde kısa flaşlar, her gece günün özeti.",
           font=font("Bold", 32), fill=MUTED)
    img.save(path)


def make_daily_card(path, date=None):
    """Her gece gün özeti gönderisine eklenen 1200x1200 kart."""
    date = date or datetime.now()
    W = 1200
    img = Image.new("RGB", (W, W), BG)
    d = ImageDraw.Draw(img)
    for i in range(0, W, 60):
        d.line([(i, 0), (i, W)], fill=BG_2, width=2)
        d.line([(0, i), (W, i)], fill=BG_2, width=2)
    b = bubble(430)
    img.paste(b, ((W - 430) // 2, 70), b)

    def center(text, y, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center("GÜNÜN", 500, font("Black", 170), INK)
    center("ÖZETİ", 680, font("Black", 170), ACCENT)
    center(f"{date.day} {AYLAR[date.month - 1]} {date.year}", 890, font("ExtraBold", 60), INK)
    f = font("ExtraBold", 38)
    w = d.textlength(HANDLE, font=f)
    d.rounded_rectangle([(W - w) / 2 - 36, 1012, (W + w) / 2 + 36, 1088], 38, fill=INK)
    center(HANDLE, 1024, f, BG)
    img.save(path, quality=92)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    make_logo(os.path.join(OUT_DIR, "logo.png"), circle_preview=os.path.join(OUT_DIR, "logo_yuvarlak_onizleme.png"))
    make_banner(os.path.join(OUT_DIR, "kapak.png"))
    make_daily_card(os.path.join(OUT_DIR, "ornek_kart.png"))
    print("Görseller hazır:", OUT_DIR)


# ---------------------------------------------------------------------------
# MANŞET KARTI — her habere ait görsel (fotoğraf + manşet + kategori)
# ---------------------------------------------------------------------------
def _wrap(d, text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if d.textlength(t, font=f) <= max_w:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _cover(photo, W, H, top_bias=False):
    """Fotoğrafı kırparak W x H alanı doldurur. top_bias: portrelerde yüzü kesmemek için üstten kırp."""
    r = max(W / photo.width, H / photo.height)
    photo = photo.resize((int(photo.width * r) + 1, int(photo.height * r) + 1), Image.LANCZOS)
    x = (photo.width - W) // 2
    y = int((photo.height - H) * (0.18 if top_bias else 0.5))
    return photo.crop((x, y, x + W, y + H))


def make_headline_card(path, kategori, baslik, photo_path=None, size=(1200, 675), credit=None,
                       stock=False, etki="", arsiv=False):
    """Üstte haber fotoğrafı (yoksa sarı desen), altta sarı bant üzerinde manşet."""
    W, H = size
    img = Image.new("RGB", (W, H), BG)
    photo_h = int(H * (0.52 if H > W * 0.8 else 0.50))
    band_y = photo_h

    # --- fotoğraf alanı ---
    if photo_path and os.path.exists(photo_path):
        try:
            ph = _cover(Image.open(photo_path).convert("RGB"), W, photo_h, top_bias=bool(credit))
            img.paste(ph, (0, 0))
            # alta doğru hafif karartma
            grad = Image.new("L", (1, photo_h))
            for y in range(photo_h):
                grad.putpixel((0, y), int(110 * max(0, (y - photo_h * .55) / (photo_h * .45))))
            shade = Image.new("RGB", (W, photo_h), INK)
            img.paste(shade, (0, 0), grad.resize((W, photo_h)))
        except Exception:
            photo_path = None
            credit = None   # fotoğraf yoksa kaynak notu da yazılmasın
    if not photo_path:
        credit = None   # fotoğraf yoksa kaynak notu / "Temsili" yazılmasın
        d0 = ImageDraw.Draw(img)
        for i in range(0, W, 50):
            d0.line([(i, 0), (i, photo_h)], fill=BG_2, width=2)
        for j in range(0, photo_h, 50):
            d0.line([(0, j), (W, j)], fill=BG_2, width=2)
        b = bubble(int(photo_h * .8))
        img.paste(b, ((W - b.width) // 2, int(photo_h * .08)), b)

    d = ImageDraw.Draw(img)
    # --- sarı bant ---
    d.rectangle([0, band_y, W, H], fill=BG)
    pad = int(W * .05)
    # kategori etiketi (fotoğraf/bant sınırının üstüne taşar)
    fk = font("Black", int(H * .045))
    kt = kategori.replace("i", "İ").replace("ı", "I").upper()
    kw = d.textlength(kt, font=fk)
    ph_ = int(H * .075)
    d.rounded_rectangle([pad, band_y - ph_ // 2, pad + kw + 50, band_y + ph_ // 2], ph_ // 2, fill=ACCENT)
    d.text((pad + 25, band_y - ph_ // 2 + (ph_ - fk.size) // 2 - 4), kt, font=fk, fill=WHITE)

    # manşet: sığana kadar küçült (en fazla 3 satır)
    footer_h = int(H * .09)
    area_top, area_bot = band_y + ph_ // 2 + int(H * .03), H - footer_h - int(H * .02)
    fe = font("ExtraBold", int(H * .036))
    if etki:   # "Cebinize etkisi" satırı manşetin altında, alt bilgi şeridinin hemen üstünde
        area_bot -= int(fe.size * 1.9)
    s = int(H * .085)
    while s > 18:
        f = font("Black", s)
        lines = _wrap(d, baslik, f, W - 2 * pad)
        if len(lines) <= 3 and len(lines) * s * 1.18 <= area_bot - area_top:
            break
        s -= 2
    y = area_top
    for ln in lines:
        d.text((pad, y), ln, font=f, fill=INK)
        y += int(s * 1.18)

    if etki:
        et = etki if d.textlength(etki, font=fe) <= W - 2 * pad - 40 else etki[:60].rsplit(" ", 1)[0] + "…"
        ey = H - footer_h - int(fe.size * 1.75)
        tw = d.textlength(et, font=fe)
        d.rounded_rectangle([pad - 4, ey - 6, pad + tw + 28, ey + fe.size + 14], 12, fill=INK)
        d.text((pad + 12, ey), et, font=fe, fill=BG)

    # alt bilgi: logo + hesap
    fy = H - footer_h
    d.rectangle([0, fy, W, H], fill=INK)
    lb = bubble(int(footer_h * .9), fill=BG, line=INK, dot=ACCENT)
    img.paste(lb, (pad - 6, fy + int(footer_h * .05)), lb)
    fn = font("Black", int(footer_h * .42))
    x = pad + lb.width + 8
    for p, c in [("Ne", ACCENT), ("Haber", BG), ("Özet", ACCENT)]:
        d.text((x, fy + (footer_h - fn.size) // 2 - 4), p, font=fn, fill=c)
        x += d.textlength(p, font=fn)
    fh = font("ExtraBold", int(footer_h * .34))
    d.text((W - pad - d.textlength(HANDLE, font=fh), fy + (footer_h - fh.size) // 2 - 3),
           HANDLE, font=fh, fill=BG)
    if arsiv and photo_path:   # yerin/kurumun arşiv fotoğrafı: olay anı sanılmasın diye okunur etiket
        fs = font("ExtraBold", max(16, int(H * .024)))
        t = "Arşiv fotoğrafı"
        tw = d.textlength(t, font=fs)
        x1, y1 = W - tw - 52, 20
        d.rounded_rectangle([x1, y1, W - 20, y1 + fs.size + 18], 10, fill=BG)
        d.text((x1 + 16, y1 + 6), t, font=fs, fill=INK)
    if stock and photo_path and not credit:   # küçük, yarı saydam "Temsili" notu (fotoğrafın sağ üst köşesi)
        fs = font("SemiBold", max(12, int(H * .017)))
        t = "Temsili"
        tw = d.textlength(t, font=fs)
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        x1, y1 = W - tw - 22, 10
        od.rounded_rectangle([x1, y1, W - 10, y1 + fs.size + 10], 6, fill=(0, 0, 0, 90))
        od.text((x1 + 6, y1 + 3), t, font=fs, fill=(255, 255, 255, 200))
        img.paste(Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB"))
        d = ImageDraw.Draw(img)
    if credit:  # Wikimedia lisansı gereği fotoğraf sahibi + lisans
        s, t = max(14, int(H * .022)), credit   # sığmazsa küçülür; lisans adı hiç kesilmez
        while s > 12 and d.textlength(t, font=font("Bold", s)) > W - 2 * pad - 16:
            s -= 1
        fc = font("Bold", s)
        tw = d.textlength(t, font=fc)
        x1, y1 = W - pad - tw - 16, band_y - int(H * .075) // 2 - fc.size - 18
        d.rounded_rectangle([x1, y1, W - pad, y1 + fc.size + 12], 8, fill=INK)
        d.text((x1 + 8, y1 + 3), t, font=fc, fill=WHITE)
    img.save(path, quality=92)


# ---------------------------------------------------------------------------
# INSTAGRAM SLAYTLARI (4:5 dikey, 1080x1350)
# ---------------------------------------------------------------------------
IG_SIZE = (1080, 1350)


def _grid(d, W, H, step=54):
    for i in range(0, W, step):
        d.line([(i, 0), (i, H)], fill=BG_2, width=2)
    for j in range(0, H, step):
        d.line([(0, j), (W, j)], fill=BG_2, width=2)


def _ig_footer(img, d, W, H, page=None):
    fh = 96
    fy = H - fh
    d.rectangle([0, fy, W, H], fill=INK)
    lb = bubble(84, fill=BG, line=INK, dot=ACCENT)
    img.paste(lb, (48, fy + 6), lb)
    fn = font("Black", 40)
    x = 48 + lb.width + 10
    for p, c in [("Ne", ACCENT), ("Haber", BG), ("Özet", ACCENT)]:
        d.text((x, fy + 22), p, font=fn, fill=c)
        x += d.textlength(p, font=fn)
    fs = font("ExtraBold", 32)
    t = page or HANDLE
    d.text((W - 48 - d.textlength(t, font=fs), fy + 28), t, font=fs, fill=BG)


def make_ig_cover(path, date=None, title1="GÜNÜN", title2="ÖZETİ", sub=None):
    """Carousel kapağı: GÜNÜN ÖZETİ + tarih + 'kaydır' çağrısı."""
    date = date or datetime.now()
    W, H = IG_SIZE
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    _grid(d, W, H)
    b = bubble(420)
    img.paste(b, ((W - 420) // 2, 80), b)

    def center(text, y, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    center(title1, 520, font("Black", 170), INK)
    center(title2, 700, font("Black", 170), ACCENT)
    center(sub or f"{date.day} {AYLAR[date.month - 1]} {date.year}", 910, font("ExtraBold", 62), INK)
    f = font("Black", 44)
    t = "KAYDIR"
    tw = d.textlength(t, font=f)
    aw = 46                                   # ok genişliği
    w = tw + 24 + aw
    x0 = (W - w) / 2
    d.rounded_rectangle([x0 - 44, 1060, x0 + w + 44, 1146], 43, fill=INK)
    d.text((x0, 1074), t, font=f, fill=BG)
    ax, ay = x0 + tw + 24, 1103               # çizilmiş ok (→)
    d.rectangle([ax, ay - 5, ax + aw - 18, ay + 5], fill=BG)
    d.polygon([(ax + aw - 22, ay - 18), (ax + aw, ay), (ax + aw - 22, ay + 18)], fill=BG)
    _ig_footer(img, d, W, H)
    img.save(path, "JPEG", quality=92)


def make_ig_list_slide(path, kategori, items, page=None):
    """Bir kategori / haber listesi slaytı: başlık + madde madde haberler (otomatik boyut)."""
    W, H = IG_SIZE
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    _grid(d, W, H)
    pad = 64
    # kategori başlığı
    fk = font("Black", 84)
    kt = kategori.replace("i", "İ").replace("ı", "I").upper()
    d.rounded_rectangle([pad, 70, pad + d.textlength(kt, font=fk) + 70, 200], 64, fill=ACCENT)
    d.text((pad + 35, 82), kt, font=fk, fill=WHITE)

    top, bottom = 250, H - 96 - 50
    max_w = W - 2 * pad - 50
    s = 52
    while s > 26:
        f = font("Bold", s)
        blocks = [_wrap(d, it, f, max_w) for it in items]
        lh = int(s * 1.28)
        total = sum(len(b) * lh for b in blocks) + (len(blocks) - 1) * int(s * 1.1)
        if total <= bottom - top:
            break
        s -= 2
    y = top + max(0, (bottom - top - total) // 3)
    for b in blocks:
        cy = y + lh // 2
        d.ellipse([pad, cy - 13, pad + 26, cy + 13], fill=ACCENT)
        for ln in b:
            d.text((pad + 50, y), ln, font=f, fill=INK)
            y += lh
        y += int(s * 1.1)
    _ig_footer(img, d, W, H, page)
    img.save(path, "JPEG", quality=92)


def make_ig_follow(path):
    """Kaydırmanın son slaytı: takip çağrısı."""
    W, H = IG_SIZE
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    b = bubble(380, fill=BG, line=INK, dot=ACCENT)
    img.paste(b, ((W - 380) // 2, 150), b)

    def center(text, y, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    f = font("Black", 96)
    x = (W - sum(d.textlength(p, font=f) for p in ("Ne", "Haber", "Özet"))) / 2
    for p, c in [("Ne", ACCENT), ("Haber", BG), ("Özet", ACCENT)]:
        d.text((x, 590), p, font=f, fill=c)
        x += d.textlength(p, font=f)
    center("Gündemi kaçırma!", 740, font("Black", 70), WHITE)
    center("Günde 3 flaş, her gece günün özeti.", 840, font("Bold", 40), BG)
    fb = font("Black", 52)
    t = "TAKİP ET"
    w = d.textlength(t, font=fb)
    d.rounded_rectangle([(W - w) / 2 - 70, 960, (W + w) / 2 + 70, 1068], 54, fill=BG)
    center(t, 978, fb, INK)
    center(HANDLE, 1120, font("ExtraBold", 44), BG)
    img.save(path, "JPEG", quality=92)


def make_ig_sections_slide(path, sections, page=None):
    """Birden çok kategori tek slaytta: [(kategori, [madde, ...]), ...] — otomatik boyut."""
    W, H = IG_SIZE
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    _grid(d, W, H)
    pad = 64
    top, bottom = 60, H - 96 - 40
    max_w = W - 2 * pad - 46
    s = 46
    while s > 22:
        f = font("Bold", s)
        fk = font("Black", int(s * 1.15))
        lh = int(s * 1.25)
        hh = int(s * 1.15 * 1.7)              # kategori etiketi yüksekliği
        blocks = [(c, [_wrap(d, it, f, max_w) for it in items]) for c, items in sections]
        total = sum(hh + sum(len(b) * lh + int(s * .55) for b in bl) + int(s * .9)
                    for _, bl in blocks)
        if total <= bottom - top:
            break
        s -= 2
    y = top + max(0, (bottom - top - total) // 2)
    for c, bl in blocks:
        kt = c.replace("i", "İ").replace("ı", "I").upper()
        d.rounded_rectangle([pad, y, pad + d.textlength(kt, font=fk) + 44, y + hh - 10],
                            (hh - 10) // 2, fill=ACCENT)
        d.text((pad + 22, y + (hh - 10 - fk.size) // 2 - 4), kt, font=fk, fill=WHITE)
        y += hh + 6
        for b in bl:
            cy = y + lh // 2
            d.ellipse([pad, cy - 10, pad + 20, cy + 10], fill=INK)
            for ln in b:
                d.text((pad + 40, y), ln, font=f, fill=INK)
                y += lh
            y += int(s * .55)
        y += int(s * .9)
    _ig_footer(img, d, W, H, page)
    img.save(path, "JPEG", quality=92)


# ---------------------------------------------------------------------------
# REELS / STORY KARESİ (9:16 dikey, 1080x1920)
# 4:5 Instagram kartı ortada; üst ve alt boşluk Instagram'ın yazı/düğme alanlarına denk gelir.
# ---------------------------------------------------------------------------
STORY_SIZE = (1080, 1920)


def make_story_frame(card_path, path, top_text="", bottom_text="", hook="", detail=""):
    """9:16 kare. Uzun ekranlı telefonlarda (20:9) Instagram videoyu ekranı dolduracak kadar büyütüp
    yanlardan ~%12 kırpıyor; bu yüzden kart ve yazılar ortadaki GÜVENLİ ALANDA (yanlardan 150 px içeride)."""
    W, H = STORY_SIZE
    SAFE = 150
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    cw = W - 2 * SAFE                                   # 780 px
    ch = int(cw * IG_SIZE[1] / IG_SIZE[0])              # 975 px (4:5)
    card = Image.open(card_path).convert("RGB").resize((cw, ch), Image.LANCZOS)
    x, y = SAFE, (H - ch) // 2 + 20
    d.rounded_rectangle([x - 6, y - 6, x + cw + 6, y + ch + 6], 26, fill=BG)   # ince sarı çerçeve
    mask = Image.new("L", (cw, ch), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw, ch], 22, fill=255)
    img.paste(card, (x, y), mask)
    if hook:   # Reels'in ilk saniyesi: kaydırmayı durduran büyük manşet (güvenli alan içinde)
        hk = hook.replace("i", "İ").replace("ı", "I").upper()
        s = 80
        while s > 40:
            f = font("Black", s)
            lines = _wrap(d, hk, f, W - 2 * SAFE - 40)
            if len(lines) <= 2:
                break
            s -= 4
        lh = int(s * 1.12)
        box_h = lh * len(lines) + 36
        y0 = max(170, y - box_h - 34)
        d.rounded_rectangle([SAFE - 10, y0, W - SAFE + 10, y0 + box_h], 26, fill=ACCENT)
        for k, ln in enumerate(lines):
            tw = d.textlength(ln, font=f)
            d.text(((W - tw) / 2, y0 + 14 + k * lh), ln, font=f, fill=WHITE)
    elif top_text:
        f = font("Black", 48)
        t = top_text
        tw = d.textlength(t, font=f)
        d.rounded_rectangle([(W - tw) / 2 - 32, y - 112, (W + tw) / 2 + 32, y - 30], 41, fill=BG)
        d.text(((W - tw) / 2, y - 105), t, font=f, fill=INK)
    if bottom_text:
        f = font("ExtraBold", 38)
        tw = d.textlength(bottom_text, font=f)
        d.text(((W - tw) / 2, y + ch + 36), bottom_text, font=f, fill=BG)
    if detail:   # kartın altında: haberin detayı açıklamada (aşağı ok ile)
        _detay_hap(d, W, y + ch + (100 if bottom_text else 40), detail)
    img.save(path, "JPEG", quality=92)
    return path


def _asagi_ok(d, cx, cy, s, fill):
    """Çizilmiş aşağı ok (fontta ok işareti yok)."""
    d.rectangle([cx - s * 0.16, cy - s / 2, cx + s * 0.16, cy + s * 0.05], fill=fill)
    d.polygon([(cx - s / 2, cy), (cx + s / 2, cy), (cx, cy + s / 2)], fill=fill)


def _detay_hap(d, W, y, text):
    f = font("Black", 40)
    t = text.replace("i", "İ").replace("ı", "I").upper()
    tw = d.textlength(t, font=f)
    ok = 34
    w = tw + 22 + ok
    x0 = (W - w) / 2
    d.rounded_rectangle([x0 - 36, y, x0 + w + 36, y + 76], 38, fill=ACCENT)
    d.text((x0, y + 13), t, font=f, fill=WHITE)
    _asagi_ok(d, x0 + tw + 22 + ok / 2, y + 36, ok, WHITE)


def make_reel_end(path, line1="HABERLERİN DETAYLARI", line2="AÇIKLAMADA"):
    """Reels'in son karesi (9:16): 'Haberlerin detayları açıklamada' + aşağı ok + takip çağrısı."""
    W, H = STORY_SIZE
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    b = bubble(300, fill=BG, line=INK, dot=ACCENT)
    img.paste(b, ((W - 300) // 2, 290), b)

    def center(text, y, f, fill):
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

    def sigdir(text, start, max_w=W - 320):
        s = start
        while s > 40 and d.textlength(text, font=font("Black", s)) > max_w:
            s -= 4
        return font("Black", s)

    center(line1, 700, sigdir(line1, 92), WHITE)
    d.rounded_rectangle([170, 830, W - 170, 990], 50, fill=BG)
    center(line2, 852, sigdir(line2, 110, W - 400), INK)
    for k in range(3):   # aşağı bakan oklar: açıklamaya in
        _asagi_ok(d, W / 2, 1080 + k * 70, 60, ACCENT if k == 1 else BG)
    f = font("Black", 64)
    x = (W - sum(d.textlength(p, font=f) for p in ("Ne", "Haber", "Özet"))) / 2
    for p, c in [("Ne", ACCENT), ("Haber", BG), ("Özet", ACCENT)]:
        d.text((x, 1340), p, font=f, fill=c)
        x += d.textlength(p, font=f)
    fb = font("Black", 50)
    t = "TAKİP ET  " + HANDLE
    w = d.textlength(t, font=fb)
    d.rounded_rectangle([(W - w) / 2 - 50, 1460, (W + w) / 2 + 50, 1560], 50, fill=BG)
    center(t, 1477, fb, INK)
    img.save(path, "JPEG", quality=92)
    return path
