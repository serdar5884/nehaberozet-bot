"""Reels müziklerini (ses/*.mp3.enc) çalışmadan önce açar. Pixabay lisansı müziği ham dosya olarak dağıtmaya izin vermediği için
depoda şifreli durur; anahtar, zaten Secrets'ta olan PIXABAY_API_KEY'den türetilir (yeni secret gerekmez).
Açılamazsa çalışma DURMAZ: bot.py kendi ürettiği haber fonunu kullanır. Pixabay anahtarı değişirse mp3'ler yeni anahtarla yeniden şifrelenmeli.

  python ses_coz.py            ses/*.mp3.enc -> ses/*.mp3
  python ses_coz.py sifrele    ses/*.mp3 -> ses/*.mp3.enc
"""
import glob
import hashlib
import os
import sys

KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ses")


def _kutu():
    from nacl.secret import SecretBox
    gizli = os.getenv("PIXABAY_API_KEY", "").strip()
    if not gizli:
        raise RuntimeError("PIXABAY_API_KEY yok")
    return SecretBox(hashlib.scrypt(gizli.encode(), salt=b"nehaberozet-ses", n=2 ** 14, r=8, p=1, dklen=32))


def sifrele():
    kutu = _kutu()
    for yol in sorted(glob.glob(os.path.join(KLASOR, "*.mp3"))):
        with open(yol, "rb") as f, open(yol + ".enc", "wb") as g:
            g.write(kutu.encrypt(f.read()))
        print("[ses] şifrelendi:", os.path.basename(yol))


def coz():
    kutu = _kutu()
    for yol in sorted(glob.glob(os.path.join(KLASOR, "*.mp3.enc"))):
        with open(yol, "rb") as f:
            veri = kutu.decrypt(f.read())
        with open(yol[:-4], "wb") as g:
            g.write(veri)
        print("[ses] açıldı:", os.path.basename(yol)[:-4])


if __name__ == "__main__":
    if sys.argv[1:] == ["sifrele"]:
        sifrele()
    else:
        try:
            coz()
        except Exception as e:      # müzik yüzünden haber kaçmasın
            print(f"[ses] ⚠️ müzik açılamadı ({type(e).__name__}), botun kendi fonu kullanılacak")
