"""Serdar'ın 27 Ara 2026 onayı: sesli reklam videosu @nehaberozet'ten @bugun.hava.nasil ile ORTAK Reels olarak bir kez paylaşılır."""
import json, os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import insta
if os.getenv("GITHUB_RUN_ATTEMPT") != "1":
    sys.exit("yeniden çalıştırma: paylaşılmaz")
HERE = os.path.dirname(os.path.abspath(__file__))
metin = open(os.path.join(HERE, "aciklama.txt"), encoding="utf-8").read().strip()
T = {"access_token": insta.IG_TOKEN}
uid = insta._user_id()
son = insta._check(requests.get(f"{insta.API}/{uid}/media", timeout=30, params=dict(T, fields="caption,permalink", limit=25)), "son gönderiler")["data"]
if any("haber aramakla uğraşmayın" in (x.get("caption") or "") for x in son):
    sys.exit("reklam zaten paylaşılmış: tekrar yok")
veri = {"media_type": "REELS", "caption": metin, "share_to_feed": "true", "thumb_offset": "1000",
        "collaborators": json.dumps(["bugun.hava.nasil"]), "video_url": insta.upload_video(os.path.join(HERE, "reklam.mp4")), **T}
j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "ortak Reels")
insta._wait(j["id"], 60, 5)
mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=90, data={"creation_id": j["id"], **T}), "yayınlama")["id"]
print("YAYINLANDI", mid)
for yol, alan in ((mid, "permalink"), (f"{mid}/collaborators", "username,invite_status")):
    print(requests.get(f"{insta.API}/{yol}", timeout=30, params=dict(T, fields=alan)).json())
