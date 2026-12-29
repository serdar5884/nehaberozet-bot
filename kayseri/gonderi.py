"""10, 14 ve 18 turlarında 1'er, günde en çok 2 ortak FOTOĞRAF gönderisi. Onay beklemez.

  python -m kayseri.gonderi    (DRY_RUN=1: kartı ve açıklamayı hazırlar, paylaşmaz)
"""
import datetime
import json
import os

import requests
from PIL import Image

import insta
from kayseri import gemini, haber, kart, kural, paylas

SAATLER = (10, 14, 18)
FOTO_SINIRI = 2                                              # 3 Reels + 2 fotoğraf = günde en çok 5 haber
IMZA = f"@{haber.HESAP} ile @{haber.BIZ} ortak duyurusu"      # Reels sayacı "ortak gönderisi"ni sayar, bunu saymaz


def kart_4_5(k, etiket, yol):
    """1080x1920 sahnenin yazılı bölümünü (230-1670) 4:5 kareye oturtur."""
    tuval = Image.new("RGB", (1152, 1440), kart.SIYAH)
    tuval.paste(kart.haber(k, etiket=etiket).crop((0, 230, 1080, 1670)), (36, 0))
    tuval.resize((1080, 1350), Image.LANCZOS).save(yol, quality=92)


def paylasilmis(baslik, metin):
    r = requests.get(f"{insta.API}/{insta._user_id()}/media", timeout=30,
                     params={"fields": "caption", "limit": 50, "access_token": insta.IG_TOKEN})
    for x in insta._check(r, "son gönderiler")["data"]:
        c = x.get("caption") or ""
        if f"@{haber.HESAP}" in c and paylas.ortusme(metin, c) >= .52:
            return True
        if f"@{haber.HESAP}" in c and baslik in c:
            return True
    return False


def main():
    simdi = datetime.datetime.now(haber.TR)
    if not paylas.acik():
        return print("[gönderi] kapalı (ayar.json)")
    if simdi.hour not in SAATLER and not paylas.DRY_RUN:
        return print("[gönderi] bu turda fotoğraf gönderisi yok")
    gecmis = kural._asil_gecmis()
    if any(x.get("foto") and x["t"][:13] == simdi.isoformat()[:13] for x in gecmis):
        return print("[gönderi] bu turda zaten denendi")
    if not paylas.DRY_RUN and sum(1 for x in gecmis if x.get("foto") and x["t"][:10] == simdi.date().isoformat()) >= FOTO_SINIRI:
        return print("[gönderi] bugünkü fotoğraf sınırı doldu")
    haber.SEC += "\nÖNCELİK: elektrik/su kesintisi, yol kapanması, ulaşım değişikliği, kar/buz uyarısı ve resmi duyurular."
    try:
        k, olay = haber.sec(simdi, 13 if simdi.hour < 12 else 7, gecmis)
    except gemini.SinirDoldu as e:
        return print(f"[gönderi] Gemini şu an yanıt vermiyor ({e}); bu turda paylaşım yok")
    if not k:
        return print("[gönderi] uygun haber yok")
    etiket = "SON DAKİKA" if simdi - olay["ilk"] <= datetime.timedelta(hours=haber.SON_DAKIKA_SAAT) else "KAYSERİ GÜNDEMİ"
    k["fotolar"] = []
    os.makedirs(haber.CIKTI, exist_ok=True)
    yol = f"{haber.CIKTI}/gonderi.jpg"
    kart_4_5(k, etiket, yol)
    metin = haber.aciklama(k, olay, etiket).replace("ortak gönderisi", "ortak duyurusu")
    print("---- açıklama ----\n" + metin)
    if IMZA not in metin:
        return print("[gönderi] ortaklık satırı eksik, paylaşılmadı")
    if paylas.DRY_RUN:
        return print("[gönderi] DRY_RUN: paylaşılmadı")
    if paylasilmis(k["baslik"], metin):
        return print("[gönderi] bu haber zaten paylaşılmış")
    gecmis.append({"t": simdi.isoformat(), "baslik": k["baslik"], "kaynak_basliklar": [h["baslik"] for h in olay["haberler"]], "foto": True})
    with open(haber.GECMIS, "w", encoding="utf-8") as f:      # yayından önce yazılır: aynı haber iki kez çıkmasın
        json.dump(gecmis, f, ensure_ascii=False)
    uid = insta._user_id()
    j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data={
        "image_url": insta.upload_public(yol), "caption": metin, "collaborators": json.dumps([haber.HESAP]),
        "access_token": insta.IG_TOKEN}), "ortak fotoğraf")
    insta._wait(j["id"], 60, 5)
    mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=90,
                                     data={"creation_id": j["id"], "access_token": insta.IG_TOKEN}), "yayınlama")["id"]
    print(f"[gönderi] yayında (medya id: {mid})")


if __name__ == "__main__":
    main()
