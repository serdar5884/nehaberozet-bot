"""Okul tatili paylaşımı — NeHaberÖzet tasarımı (sarı tema) + Instagram.

Reels (ana gönderi): 1) kapak: "YARIN 12 İLDE OKULLAR TATİL!" (il adı yok, merak uyandırır)
                    2..) tatil olan il / ilçe listesi   son) takip çağrısı
  Haber Reels'leriyle aynı: canlı Türkçe erkek sesi her kartı okur, altta "Breaking News" müziği.
Hikâye: kapak kartı 9:16 çerçevede. Reels olmazsa yedek olarak kaydırmalı gönderi atılır.
"""
import math
import os

from PIL import Image, ImageDraw

import brand
from brand import ACCENT, BG, INK, WHITE, MUTED, font, IG_SIZE
from okul_yardim import tr_sira

DRY_RUN = os.getenv("DRY_RUN", "0") == "1"
AYLAR = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
NUFUS = ("İstanbul Ankara İzmir Bursa Antalya Konya Adana Şanlıurfa Gaziantep Kocaeli Mersin Diyarbakır Hatay Manisa Kayseri "
         "Samsun Balıkesir Tekirdağ Aydın Van Sakarya Denizli Muğla Eskişehir Mardin Trabzon Kahramanmaraş Malatya Erzurum").split()


def _ust(t):
    return t.replace("i", "İ").replace("ı", "I").upper()


def _kar_tanesi(d, cx, cy, r, renk, kalin=6):
    for k in range(6):
        a = math.pi / 3 * k
        x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
        d.line([cx, cy, x2, y2], fill=renk, width=kalin)
        for t in (0.55,):  # dal uçları
            bx, by = cx + r * t * math.cos(a), cy + r * t * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.pi / 4
                d.line([bx, by, bx + r * 0.3 * math.cos(b), by + r * 0.3 * math.sin(b)], fill=renk, width=kalin)
    d.ellipse([cx - kalin, cy - kalin, cx + kalin, cy + kalin], fill=renk)


def _ortala(d, W, text, y, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def _sigdir(d, text, weight, max_w, start):
    s = start
    while s > 30 and d.textlength(text, font=font(weight, s)) > max_w:
        s -= 4
    return font(weight, s)


def kapak(path, gun_adi, tarih_yazi, n, kismi, tas_say, guncelleme=False):
    W, H = IG_SIZE
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    brand._grid(d, W, H)
    # dekor: kar taneleri
    for cx, cy, r in [(110, 330, 52), (980, 300, 64), (930, 820, 40), (140, 900, 44), (1010, 560, 28), (70, 620, 26)]:
        _kar_tanesi(d, cx, cy, r, WHITE, 7 if r > 40 else 5)
    # üst etiket
    et = "GÜNCELLEME" if guncelleme else "SON DAKİKA"
    f = font("Black", 50)
    w = d.textlength(et, font=f)
    d.rounded_rectangle([(W - w) / 2 - 44, 90, (W + w) / 2 + 44, 182], 46, fill=ACCENT)
    d.text(((W - w) / 2, 104), et, font=f, fill=WHITE)
    # YARIN / BUGÜN
    _ortala(d, W, _ust(gun_adi), 225, font("Black", 120), INK)
    _ortala(d, W, tarih_yazi, 375, font("ExtraBold", 58), MUTED)
    # büyük sayı
    if n:
        sayi = f"{n} İLDE"
        _ortala(d, W, sayi, 470, _sigdir(d, sayi, "Black", W - 200, 220), INK)
        b1, b2 = "OKULLAR", "TATİL!"
    else:
        sayi = f"{tas_say} İLDE"
        _ortala(d, W, sayi, 470, _sigdir(d, sayi, "Black", W - 200, 220), INK)
        b1, b2 = "TAŞIMALI", "EĞİTİME ARA"
    # kırmızı şerit üzerinde başlık
    d.rounded_rectangle([60, 735, W - 60, 985], 40, fill=INK)
    _ortala(d, W, b1, 748, _sigdir(d, b1, "Black", W - 200, 112), BG)
    _ortala(d, W, b2, 862, _sigdir(d, b2, "Black", W - 200, 112), ACCENT if n else WHITE)
    alt = []
    if n and kismi:
        alt.append("Bazılarında yalnızca belirli ilçelerde")
    if n and tas_say:
        alt.append(f"+{tas_say} ilde yalnızca taşımalı eğitime ara")
    alt.append("Valilik kararları · teyit edildi")
    y = 1010
    for t in alt[:2]:
        _ortala(d, W, t, y, font("ExtraBold", 40), INK)
        y += 52
    # kaydır
    f = font("Black", 40)
    t = "İLLER VE İLÇELER"
    tw = d.textlength(t, font=f)
    aw = 40
    w = tw + 20 + aw
    x0 = (W - w) / 2
    d.rounded_rectangle([x0 - 40, y + 14, x0 + w + 40, y + 92], 39, fill=ACCENT)
    d.text((x0, y + 26), t, font=f, fill=WHITE)
    ax, ay = x0 + tw + 20, y + 53  # çizilmiş ok (font'ta → yok)
    d.rectangle([ax, ay - 4, ax + aw - 16, ay + 4], fill=WHITE)
    d.polygon([(ax + aw - 20, ay - 16), (ax + aw, ay), (ax + aw - 20, ay + 16)], fill=WHITE)
    brand._ig_footer(img, d, W, H)
    img.save(path, "JPEG", quality=92)


def satir(x):
    """'Ordu (Akkuş, Fatsa)' -> 'Ordu: Akkuş, Fatsa' ; 'Kars' -> 'Kars: il geneli'"""
    il = x.split(" (")[0]
    if "taşımalı" in x:
        return f"{il}: okullar açık, yalnızca taşımalı eğitime ara"
    if " (" not in x:
        return f"{il}: il genelinde tatil"
    ilc = x.split(" (", 1)[1].rstrip(")")
    if ilc == "bazı ilçeler":
        return f"{il}: bazı ilçelerde tatil"
    return f"{il}: {ilc}"


def _sayfalara_bol(maddeler, sinir=520, en_cok=9):
    sayfalar, cur, uz = [], [], 0
    for m in maddeler:
        if cur and (uz + len(m) > sinir or len(cur) >= en_cok):
            sayfalar.append(cur)
            cur, uz = [], 0
        cur.append(m)
        uz += len(m) + 40
    if cur:
        sayfalar.append(cur)
    return sayfalar


def _bir(liste):
    return liste[0] if len(liste) == 1 else ", ".join(liste[:-1]) + " ve " + liste[-1]


def aciklama(gun_adi, tarih_yazi, iller, n, tas, guncelleme):
    tam = [x.split(" (")[0] for x in iller if " (" not in x]
    kismi = [x.split(" (")[0] for x in iller if " (" in x and "taşımalı" not in x]
    bas = (f"❄️🏫 {'GÜNCELLEME: ' if guncelleme else ''}{_ust(gun_adi)} ({tarih_yazi}) "
           + (f"{n} İLDE OKULLAR TATİL!" if n else f"{len(tas)} İLDE TAŞIMALI EĞİTİME ARA!"))
    par = []
    if tam:
        par.append(f"{_bir(tam)}: il genelinde eğitime ara verildi.")
    if kismi:
        par.append(f"{_bir(kismi)} illerinin bazı ilçelerinde okullar tatil." if len(kismi) > 1
                   else f"{kismi[0]} ilinin bazı ilçelerinde okullar tatil.")
    if tas:
        par.append(f"{_bir(tas)}: okullar açık, yalnızca taşımalı eğitime ara verildi.")
    liste = "\n".join("📍 " + satir(x) for x in iller)
    etiket_il = sorted({x.split(' (')[0] for x in iller if 'taşımalı' not in x},
                       key=lambda i: NUFUS.index(i) if i in NUFUS else 99)[:3]
    etiketler = ["#okullartatil", "#kartatili", "#sondakika"] + [f"#{i}okultatil" for i in etiket_il] + ["#nehaberözet"]
    govde = "\n\n".join([bas, " ".join(par), liste,
                         "ℹ️ Kararlar valilik açıklamalarına dayanır ve paylaşımdan önce teyit edildi. "
                         "Yeni karar geldikçe güncelleme paylaşırız.",
                         "💬 Senin ilinde durum ne? Yorumlara yaz.",
                         "📤 Öğrenci ve velilere gönder · 🔔 Bildirimleri aç",
                         "Kaynak: Valilik açıklamaları",
                         " ".join(etiketler)])
    if len(govde) > 2150:  # Instagram sınırı: liste kısalır, tamamı görsellerde
        kisa = "\n".join("📍 " + satir(x) for x in iller[:12]) + "\n… tam liste görsellerde"
        govde = govde.replace(liste, kisa)[:2150]
    return govde


def _okunus(maddeler):
    """Liste sayfasının seslendirme metni."""
    out = []
    for m in maddeler:
        il, ne = m.split(": ", 1)
        if ne.startswith("il genelinde"):
            out.append(f"{il} il genelinde.")
        elif ne.startswith("okullar açık"):
            out.append(f"{il}: okullar açık, yalnızca taşımalı eğitime ara verildi.")
        elif ne.startswith("bazı"):
            out.append(f"{il}, bazı ilçelerde.")
        else:
            out.append(f"{il}: {ne}.")
    return " ".join(out)


def nehaber_paylas(gun, iller, simdi, cikti, guncelleme=False):
    """Kartları ve Reels'i üretir, Instagram'da paylaşır. Başarılıysa True (DRY_RUN'da üretip True döner)."""
    os.environ.setdefault("MODE", "flash")  # Reels müziği: "Breaking News"
    import insta
    import bot
    os.makedirs(cikti, exist_ok=True)
    iller = sorted(iller, key=tr_sira)
    gun_adi = "Bugün" if gun == simdi.date() else "Yarın"
    tarih_yazi = f"{gun.day} {AYLAR[gun.month]} {GUNLER[gun.weekday()]}"
    tas = [x.split(" (")[0] for x in iller if "taşımalı" in x]
    n = len(iller) - len(tas)
    kismi = any(" (" in x and "taşımalı" not in x for x in iller)
    on = os.path.join(cikti, f"okul_{gun:%Y%m%d}_{simdi:%H%M}")
    gorseller = [on + "_1.jpg"]
    kapak(gorseller[0], gun_adi, tarih_yazi, n, kismi, len(tas), guncelleme)
    sayfalar = _sayfalara_bol([satir(x) for x in iller])[:8]
    for i, s in enumerate(sayfalar, 2):
        p = f"{on}_{i}.jpg"
        baslik = "Tatil olan iller" if len(sayfalar) == 1 else f"Tatil olan iller {i - 1}/{len(sayfalar)}"
        brand.make_ig_list_slide(p, baslik, s)
        gorseller.append(p)
    # seslendirme metinleri: kapak + her liste sayfası
    baslik_ses = (f"{'Güncelleme! ' if guncelleme else 'Son dakika! '}{gun_adi} {tarih_yazi}, "
                  + (f"{n} ilde okullar tatil!" if n else f"{len(tas)} ilde taşımalı eğitime ara verildi!")
                  + (" Bazılarında yalnızca belirli ilçelerde." if kismi else "") + " İşte tam liste.")
    metinler = [baslik_ses] + [_okunus(s) for s in sayfalar]
    hook = f"{_ust(gun_adi)} {n} İLDE OKULLAR TATİL!" if n else f"{_ust(gun_adi)} TAŞIMALI EĞİTİME ARA!"
    reel = on + ".mp4"
    try:
        bot.REEL_HOOK[:] = [hook]
        bot.make_reel(gorseller, reel, "OKUL TATİLİ", texts=metinler)
        print("Reels hazır:", reel)
    except Exception as e:
        print("⚠️ Reels üretilemedi:", str(e)[:300])
        reel = None
    hikaye = brand.make_story_frame(gorseller[0], on + "_hikaye.jpg", top_text="OKUL TATİLİ",
                                    bottom_text="Tam liste sayfamızda · " + brand.HANDLE)
    cap = aciklama(gun_adi, tarih_yazi, iller, n, tas, guncelleme)
    print("---- Okul tatili Reels açıklaması ----\n" + cap)
    if DRY_RUN:
        return True
    if not insta.enabled():
        print("Instagram ayarları eksik, paylaşılamadı")
        return False
    paylasildi = False
    if reel:   # Instagram bazen videoyu ilk denemede işleyemiyor (ProcessingFailed): 3 kez dene
        import time
        for deneme in range(1, 4):
            try:
                insta.publish_reel(os.path.abspath(reel), cap, cover_path=os.path.abspath(gorseller[0]))
                paylasildi = True
                break
            except Exception as e:
                print(f"⚠️ Reels denemesi {deneme}/3 olmadı:", str(e)[:300])
                if deneme < 3:
                    time.sleep(45)
        if not paylasildi:
            print("⚠️ Reels 3 denemede paylaşılamadı, kaydırmalı gönderi atılıyor")
    if not paylasildi:
        takip = on + "_takip.jpg"
        brand.make_ig_follow(takip)
        try:
            insta.publish_carousel(gorseller + [takip], cap)
        except Exception as e:
            print("⚠️ Okul tatili paylaşılamadı:", str(e)[:300])
            return False
    try:
        insta.publish_story(hikaye)
    except Exception as e:  # hikâye olmasa da paylaşım yapıldı sayılır
        print("Hikâye paylaşılamadı:", str(e)[:200])
    return True
