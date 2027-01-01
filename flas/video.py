"""Son dakika tasarımlı gün içi Reels: kart.py'nin sahnelerini sesli, müzikli dikey videoya çevirir."""
import os
import subprocess
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageChops, ImageDraw

from flas import kart
from flas import yeni

YENI = os.getenv("FLAS_YENI", "1") == "1"     # 0: eski son dakika tasarımı (açılış lambası + kart)

FPS = 30
W, H = kart.W, kart.H
GECIS = 9                    # kare: kırmızı şeritli sahne geçişi
SON_SES = "Haberlerin detayları açıklamada. Gündemi kaçırmamak için Ne Haber Özet'i takip edin."


def _bugun():
    return datetime.now(timezone(timedelta(hours=3))).date()


def kartlar(liste, on_ek):
    """Her haber için tam kart (9:16) ve 4:5 dilimini yazar; k["kapak"] = 9:16 dosyası. Dönüş: 4:5 slayt yolları."""
    slaytlar = []
    for i, k in enumerate(liste):
        foto = None
        if k.get("foto"):
            try:
                k["_foto"] = Image.open(k["foto"]).convert("RGB")
                k["_foto"].thumbnail((2400, 2400), Image.LANCZOS)
                if k.get("kisi"):
                    k["_foto"] = kart.portre(k["_foto"])
                foto = kart.foto_kirp(k["_foto"])
            except Exception as e:
                print(f"[flas] fotoğraf açılamadı: {e}")
                k["_foto"] = None
        img = kart.haber(k, i + 1, len(liste), foto)
        k["kapak"], dilim = f"{on_ek}{i}.jpg", f"{on_ek}{i}_45.jpg"
        kapak = img
        if YENI:
            try:
                kapak = yeni.Sahne(k, i + 1, len(liste), 1).son()
            except Exception as e:
                print(f"[flas] yeni kapak çizilemedi: {e}")
        kapak.save(k["kapak"], "JPEG", quality=93)
        kart.dilim(img).save(dilim, "JPEG", quality=93)
        slaytlar.append(dilim)
    return slaytlar


def takip(yol):
    kart.dilim(kart.kapanis()).save(yol, "JPEG", quality=93)


def story(k, yol):
    img = Image.open(k["kapak"]).convert("RGB")
    d = ImageDraw.Draw(img)
    f = kart.yazi("egik", 60)
    w = kart.gen("TÜM HABERLER PROFİLDE", f)
    kart.serit(d, 540 - w / 2 - 30, 1608, 540 + w / 2 + 30, 1688, kart.KIRMIZI, 11)
    d.text((540, 1648), "TÜM HABERLER PROFİLDE", font=f, fill=kart.BEYAZ, anchor="mm")
    img.save(yol, "JPEG", quality=93)
    return yol


class _Haber:
    """Bir haber sahnesi: yazılar sabit, fotoğraf yavaşça yakınlaşır.
    Sahne siyah ve beyaz fotoğrafla iki kez çizilir; fark, fotoğrafın her noktada ne kadar göründüğünü verir."""

    def __init__(self, k, no, adet, kare):
        self.k, self.kare = k, kare
        w, h = kart.FOTO[2], kart.FOTO[3] - kart.FOTO[1]
        self.foto = k.get("_foto")
        if not self.foto:
            self.taban = [kart.haber(k, no, adet, None, a) for a in range(3)]
            return
        self.alan = kart.FOTO
        siyah, beyaz = Image.new("RGB", (w, h)), Image.new("RGB", (w, h), (255, 255, 255))
        self.taban = [kart.haber(k, no, adet, siyah, a) for a in range(3)]
        self.alt = self.taban[0].crop(self.alan)
        self.gec = ImageChops.subtract(kart.haber(k, no, adet, beyaz, 0).crop(self.alan), self.alt)

    def __call__(self, i):
        t = i - GECIS                                     # manşet geçiş biter bitmez gelir: önce beyaz, sonra sarı
        a = 0 if t < 0 else 1 if t < 7 else 2
        img = self.taban[a].copy()
        if a and t in (0, 1, 2, 7, 8, 9):                 # yumuşak belirme
            img = Image.blend(self.taban[a - 1], self.taban[a], ((t % 7) + 1) / 4)
        if self.foto:
            f = kart.foto_kirp(self.foto, 1 + .07 * (i + 1) / self.kare)
            img.paste(ImageChops.add(self.alt, ImageChops.multiply(f, self.gec)), self.alan[:2])
        return img


def _gecis(a, b, o):
    """Eğik kırmızı şerit soldan sağa süpürür, arkasından yeni sahne gelir."""
    x = -420 + (W + 840) * o
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([(-900, 0), (x + 200, 0), (x - 200, H), (-900, H)], fill=255)
    img = Image.composite(b, a, m)
    d = ImageDraw.Draw(img)
    for dx, g, r in ((0, 150, kart.KIRMIZI), (165, 40, (250, 250, 250)), (220, 60, kart.KIRMIZI)):
        d.polygon([(x + 200 + dx, 0), (x + 200 + dx + g, 0), (x - 200 + dx + g, H), (x - 200 + dx, H)], fill=r)
    return img


def uret(bot, liste, out, kanca="", soru=""):
    """bot: seslendirme ve ffmpeg yardımcıları (bot.py modülü). liste: bot.flas_kartlari() çıktısı. Dönüş: mp4 yolu."""
    adet = len(liste)
    # açılış "SON DAKİKA!" yalnız ilk haber gerçekten son dakikaysa; değilse aynı tasarımda "FLAŞ HABER!"
    son = bool(liste[0].get("sondakika"))
    etiket, ses0 = ("SON DAKİKA!", "Son dakika!") if son else ("FLAŞ HABER!", "Flaş haberler!")
    soru = yeni.soru_temiz(soru) if YENI else ""
    if YENI:
        soru = soru or "Bugün ne oldu?"
        ses0 = soru
    sesler = bot.seslendir([ses0] + [k["baslik"] for k in liste] + [SON_SES])
    sure = [bot.okuma_suresi(k["baslik"], 3.2, 5.0) for k in liste]
    if sesler:
        sure = [max(s, d + .75) for s, (_, d) in zip(sure, sesler[1:-1])]
    ac = max(1.5, sesler[0][1] + .35) if sesler else 1.5
    if YENI:                                  # soru + fotoğrafın açılışı + cevap kutusu görünsün
        ac = max(3.2, ac + 1.6)
    kap = sesler[-1][1] + .9 if sesler else 3.5
    sureler = [round(s * FPS) for s in [ac] + sure + [kap]]
    toplam = sum(sureler) / FPS
    muzik, filtre = bot._ses(toplam)
    cmd = [bot._ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "-"] + muzik
    if sesler:
        fc, bas = ["[1:a]volume=0.16,aformat=channel_layouts=stereo[m]"], 0
        for i, ((yol, _), n) in enumerate(zip(sesler, sureler)):
            cmd += ["-i", yol]
            ms = int((bas / FPS + (.3 if i else .1)) * 1000)
            fc.append(f"[{i + 2}:a]aformat=channel_layouts=stereo,volume=1.6,adelay={ms}|{ms}[s{i}]")
            bas += n
        fc.append("[m]" + "".join(f"[s{i}]" for i in range(len(sesler))) + f"amix=inputs={len(sesler) + 1}:normalize=0:duration=first,{filtre}[a]")
        fc = ";".join(fc)
    else:
        fc = f"[1:a]{filtre}[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v:0", "-map", "[a]", "-t", f"{toplam:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "21", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
            "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    isikli = [] if YENI else [kart.acilis(etiket, kanca, _bugun(), adet, q) for q in (1.0, .72, .42, .15, .42, .72)]
    onceki = None
    try:
        for s, n in enumerate(sureler):
            if s == 0 and YENI:
                sahne = yeni.Acilis(soru, kanca or liste[0]["baslik"], liste[0], n)
            elif s == 0:
                sahne = lambda i: isikli[(i // 3) % 6]                       # tepe lambası yanıp söner
            elif s <= adet and YENI:
                sahne = yeni.Sahne(liste[s - 1], s, adet, n)
            elif s <= adet:
                sahne = _Haber(liste[s - 1], s, adet, n)
            else:
                bitis = kart.kapanis()
                sahne = lambda i: bitis
            for i in range(n):
                img = sahne(i)
                if onceki is not None and i < GECIS:
                    img = _gecis(onceki, img, (i + 1) / (GECIS + 1))
                p.stdin.write(img.tobytes())
            onceki = sahne(n - 1)
    finally:
        p.stdin.close()
        kod = p.wait()
    if kod:
        raise RuntimeError("video birleştirilemedi")
    print(f"[flas] video hazır: {etiket} {adet} haber, {toplam:.1f} sn, {os.path.getsize(out) // 1024} KB, ses {'var' if sesler else 'yok'}")
    return out
