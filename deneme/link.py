import collections, os, time, requests, insta
from PIL import Image
Image.effect_noise((1080, 1920), 60).convert("RGB").save("_d.jpg", quality=88)
G = requests.get
ilk = collections.Counter(); sonra = []
for i in range(12):
    try:
        u = insta._upload_github("_d.jpg"); ilk["200"] += 1
        if i == 0: print("[deneme] adres türü:", u.split("?")[0].split("/")[2], "anahtarlı" if "token=" in u else "anahtarsız")
    except Exception as e:
        m = str(e)[:60]; ilk[m] += 1
        u = f"https://raw.githubusercontent.com/{insta.GH_REPO}/{insta._gh_dal}/gecici/{insta._gh_sayac}.jpg"
        t = time.time()
        for _ in range(15):
            time.sleep(1); k = G(u, timeout=20).status_code
            if k == 200: break
        sonra.append((k, round(time.time() - t, 1)))
print("[deneme] ilk açılış:", dict(ilk)); print("[deneme] hata sonrası (kod, sn):", sonra)
