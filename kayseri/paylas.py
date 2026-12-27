"""Hazırlanan Kayseri videosunu @nehaberozet'ten ORTAK Reels olarak paylaşır, @kayseri.guncelhaber38'e davet gider. Hikâye YAPILMAZ (Serdar, 27 Ara 2026).

Serdar 27 Ara 2026: "Bu sayfaya benim onayım olmadan tüm haberleri otomatik gönder". Bu yüzden onay beklemez; güvenlik haber.py'deki denetimlerdedir.
Kapatmak: kayseri/ayar.json -> "acik": false.   python -m kayseri.paylas   (DRY_RUN=1: yalnız okur, paylaşmaz)
"""
import datetime
import json
import os
import re
import sys

import requests

import insta
from kayseri import haber, kaynak

IZGARA = (os.getenv("KAYSERI_IZGARA") or "0") == "1"      # 0: @nehaberozet ana ızgarasında görünmez, Reels sekmesinde durur
DRY_RUN = os.getenv("DRY_RUN", "0") == "1"
IMZA = f"@{haber.HESAP} ile @{haber.BIZ} ortak gönderisi"


def acik():
    with open(os.path.join(os.path.dirname(__file__), "ayar.json"), encoding="utf-8") as f:
        return json.load(f).get("acik") is True


def ortusme(a, b):
    """İki açıklamanın haber bölümünde ortak sözcük kökü oranı (başlık farklı yazılsa da aynı olayı yakalar)."""
    A, B = ({w[:5] for w in re.findall(r"[a-z0-9]{4,}", kaynak.sade(t.split("🗓")[0])) if w[:5] != "kayse"} for t in (a, b))
    return len(A & B) / max(1, min(len(A), len(B)))


def _engel(baslik, metin):
    """Instagram'daki son gönderilere bakar: aynı haber çıkmış mı, bugünkü sınır dolmuş mu? Okunamazsa hata verir (paylaşılmaz)."""
    r = requests.get(f"{insta.API}/{insta._user_id()}/media", timeout=30, params={
        "fields": "caption,timestamp", "limit": 50, "access_token": insta.IG_TOKEN})
    son = [x for x in insta._check(r, "son gönderiler")["data"] if IMZA in (x.get("caption") or "")]
    bugun = datetime.datetime.now(haber.TR).date()
    n = sum(datetime.datetime.strptime(x["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(haber.TR).date() == bugun for x in son)
    print(f"[paylaş] son 50 gönderide {len(son)} Kayseri ortak gönderisi, bugün {n}")
    if n >= haber.GUNLUK_SINIR:
        return f"bugünkü sınır doldu ({n})"
    for x in son:
        eski = (x["caption"].split("\n") + ["", ""])[1]
        if kaynak.benzer(baslik, eski) >= .5 or ortusme(metin, x["caption"]) >= .52:
            return f"bu haber zaten paylaşılmış: {eski}"
    return None


def yukle(video, kapak, metin):
    """Ortak davetli Reels kapsayıcısı; yayınlamaz. Davet kurulamazsa hata verir: haber ortaksız paylaşılmaz."""
    uid = insta._user_id()
    veri = {"media_type": "REELS", "upload_type": "resumable", "caption": metin, "share_to_feed": "true" if IZGARA else "false",
            "collaborators": json.dumps([haber.HESAP]), "access_token": insta.IG_TOKEN}
    try:
        veri["cover_url"] = insta.upload_public(kapak)
    except Exception as e:
        print("[paylaş] kapak yüklenemedi, videodan kare seçilecek:", insta._gizle(e)[:160])
        veri["thumb_offset"] = "3000"
    try:
        j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "ortak Reels")
        with open(video, "rb") as f:
            r = requests.post(j.get("uri") or f"{insta.RUPLOAD}/{j['id']}", data=f.read(), timeout=300, headers={
                "Authorization": f"OAuth {insta.IG_TOKEN}", "offset": "0", "file_size": str(os.path.getsize(video))})
        insta._check(r, "video yükleme")
        insta._wait(j["id"], 60, 5)
    except Exception as e:                                # henüz yayınlanmadı: aynı ortak gönderi video linkiyle denenir
        print("[paylaş] doğrudan yükleme olmadı, linkle deneniyor:", insta._gizle(e)[:200])
        veri.pop("upload_type")
        veri["video_url"] = insta.upload_video(video)
        j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "ortak Reels (link)")
        insta._wait(j["id"], 60, 5)
    return j["id"]


def main():
    k = haber.CIKTI
    with open(f"{k}/bilgi.json", encoding="utf-8") as f:
        baslik = json.load(f)["baslik"]
    with open(f"{k}/aciklama.txt", encoding="utf-8") as f:
        metin = f.read()
    if not acik():
        return print("[paylaş] kapalı (ayar.json)")
    if IMZA not in metin:
        sys.exit("[paylaş] açıklamada ortaklık satırı yok, paylaşılmadı")
    engel = _engel(baslik, metin)
    if engel:
        return print("[paylaş] paylaşılmadı:", engel)
    if DRY_RUN:
        return print("[paylaş] DRY_RUN: paylaşılmadı")
    cid = yukle(f"{k}/kayseri.mp4", f"{k}/kayseri_kapak.jpg", metin)
    # yayınlama bir kez denenir: cevap gelmese de paylaşılmış olabilir, ikinci deneme aynı haberi iki kez çıkarır
    mid = insta._check(requests.post(f"{insta.API}/{insta._user_id()}/media_publish", timeout=90,
                                     data={"creation_id": cid, "access_token": insta.IG_TOKEN}), "yayınlama")["id"]
    print(f"[paylaş] ✅ ortak Reels yayında (medya id: {mid})")
    try:
        for yol, alan in ((mid, "permalink"), (f"{mid}/collaborators", "username,invite_status")):
            print("[paylaş]", requests.get(f"{insta.API}/{yol}", timeout=30, params={"fields": alan, "access_token": insta.IG_TOKEN}).json())
    except Exception as e:
        print("[paylaş] bağlantı okunamadı:", insta._gizle(e)[:160])


if __name__ == "__main__":
    main()
