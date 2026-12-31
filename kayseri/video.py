"""Kayseri ortak Reels'i: sahneleri sesli ve müzikli dikey videoya çevirir (kart.py çizer, ffmpeg birleştirir)."""
import os
import subprocess
import tempfile

from PIL import Image

from kayseri import kart

FPS = 30
SON_SES = "Haberin detayları açıklamada. Gelişmeler için takipte kalın."


def _ac(k):
    ay = kart.AYLAR[k["tarih"].month - 1]
    return f"{k['tarih'].day} {ay} {k['tarih'].year}"


def uret(k, out, etiket="SON DAKİKA"):
    """k: kart.haber sözlüğü + 'ses' (okunacak metin). out: mp4 yolu; yanına _kapak.jpg yazar. Dönüş: (video, kapak)."""
    import bot                                        # seslendirme ve ffmpeg yardımcıları ortak
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    sesler = bot.seslendir([k["ses"], SON_SES])
    ana, son = (sesler[0][1], sesler[1][1]) if sesler else (max(9.0, len(k["ses"].split()) / 2.6), 3.2)
    n = min(3, len(k["maddeler"]))
    acilis = 1.5
    fotolar = k.get("fotolar") or []
    foto_sn = (4.2 if len(fotolar) == 1 else 5.6) if fotolar else 0      # fotoğraflı manşet sahnesi (iki fotoğraf varsa sırayla)
    haber_sn = max(ana - acilis - foto_sn + 1.0, (1.9 if fotolar else 2.4) * (n + 1))
    kapanis = son + 0.9
    klasor = tempfile.mkdtemp()
    kareler = []                                      # (yol, süre)

    def ekle(img, sn):
        p = os.path.join(klasor, f"{len(kareler):04d}.jpg")
        img.save(p, "JPEG", quality=95, subsampling=0)
        kareler.append((p, sn))

    def gecis(a, b, adim=5):
        for i in range(1, adim):
            ekle(Image.blend(a, b, i / adim), 0.04)
        return b
    # 1) açılış: tepe lambası yanıp söner
    isikli = [kart.acilis(etiket + "!", p, _ac(k)) for p in (1.0, .72, .42, .15)]
    sira = [0, 1, 2, 3, 2, 1]
    for i in range(int(acilis / 0.0834)):
        ekle(isikli[sira[i % 6]], 0.0834)
    # 2) haber: önce manşet, sonra bilgiler sırayla
    onceki, kapak_img = isikli[0], None
    for f in fotolar:
        yeni = kart.foto_sahne(k, f, etiket)
        kapak_img = kapak_img or yeni
        gecis(onceki, yeni)
        ekle(yeni, foto_sn / len(fotolar) - 0.16)
        onceki = yeni
    paylar = [.8] + [.7] * n                          # bilgiler ilk yarıda tamamlanır, sonra kart okunur
    paylar[-1] = 1.9
    for a in range(n + 1):
        yeni = kart.haber(k, adim=a, etiket=etiket)
        gecis(onceki, yeni)
        ekle(yeni, haber_sn * paylar[a] / sum(paylar) - 0.16)
        onceki = yeni
    kapak = os.path.splitext(out)[0] + "_kapak.jpg"
    (kapak_img or onceki).save(kapak, "JPEG", quality=93)      # kapak: fotoğraflı manşet; yoksa bütün bilgilerin göründüğü sahne
    # 3) kapanış
    bitis = kart.kapanis()
    gecis(onceki, bitis)
    ekle(bitis, kapanis)
    toplam = sum(s for _, s in kareler)
    muzik, filtre = bot._ses(toplam)
    cmd = [bot._ffmpeg(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-"] + muzik
    if sesler:
        t2 = int((toplam - kapanis + 0.25) * 1000)
        cmd += ["-i", sesler[0][0], "-i", sesler[1][0]]
        fc = (f"[1:a]volume=0.16,aformat=channel_layouts=stereo[m];[2:a]aformat=channel_layouts=stereo,volume=1.6,adelay=300|300[a1];"
              f"[3:a]aformat=channel_layouts=stereo,volume=1.6,adelay={t2}|{t2}[a2];[m][a1][a2]amix=inputs=3:normalize=0:duration=first,{filtre}[a]")
    else:
        fc = f"[1:a]{filtre}[a]"
    cmd += ["-filter_complex", fc, "-map", "0:v:0", "-map", "[a]", "-t", f"{toplam:.2f}", "-vf", "scale=in_range=pc:out_range=tv", "-r", "30", "-color_range", "tv", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
            "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", out]
    # kareler tek tek borudan verilir (ffmpeg'in "concat" listesi hareketsiz son sahneyi kesiyordu)
    p, t, yazilan = subprocess.Popen(cmd, stdin=subprocess.PIPE), 0.0, 0
    for yol, sn in kareler:
        t += sn
        with open(yol, "rb") as f:
            veri = f.read()
        while yazilan < round(t * FPS):
            p.stdin.write(veri)
            yazilan += 1
    p.stdin.close()
    if p.wait():
        raise RuntimeError("video birleştirilemedi")
    print(f"[kayseri] video hazır: {toplam:.1f} sn, {os.path.getsize(out) // 1024} KB, ses {'var' if sesler else 'yok'}")
    return out, kapak
