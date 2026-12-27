"""Serdar'ın 27 Ara 2026 13:51'deki isteği: bugün onayladığı iki ortak video hikâye olarak da çıksın. Bir kez çalışır."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import insta
from kayseri import onay
if os.getenv("GITHUB_RUN_ATTEMPT") != "1":
    sys.exit("yeniden çalıştırma: paylaşılmaz")
T = {"access_token": insta.IG_TOKEN}
for dosya, reel in (("tek/1.mp4", "17931188790199174"), ("tek/2.mp4", "18131967742912800")):
    r = requests.get(f"{insta.API}/{reel}", params=dict(T, fields="permalink"), timeout=30).json()
    if not r.get("permalink"):
        print(dosya, "Reels yok, hikâye atlandı"); continue
    try:
        print(dosya, r["permalink"], onay.hikaye(dosya))
    except Exception as e:
        print(dosya, "HATA", insta._gizle(e)[:300])
print(requests.get(f"{insta.API}/{insta._user_id()}/stories", params=dict(T, fields="id,permalink,media_type,timestamp"), timeout=30).json())
print(requests.get(f"{insta.API}/18131967742912800/collaborators", params=dict(T, fields="username,invite_status"), timeout=30).json())
