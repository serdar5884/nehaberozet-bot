"""Kayseri ortak gönderisinin onay akışı. Tamamı ücretsiz: Gemini ücretsiz katman + GitHub.

  python -m kayseri.onay hazirla   haber seç, videoyu üret, geçici dala koy, Serdar'a GitHub konusu (issue) aç. PAYLAŞMAZ.
  python -m kayseri.onay cevap     konuya yazılan cevabı uygular: "Gönder" -> ortak Reels + hikâye, "Geç" -> silinir.

Onaysız hiçbir video paylaşılmaz (Serdar, 27 Ara 2026: "ama önce benim onayımı al"). Cevabın depo sahibinden geldiğine hem kayseri.yml
hem bu dosya bakar. DRY_RUN=1: konu açmaz, dal açmaz, paylaşmaz.
"""
import base64
import datetime
import json
import os
import re
import sys

import requests

import insta
from kayseri import haber

ETIKET = "kayseri-onay"
OMUR_SAAT = 8                                             # bundan eski haber onaylansa da paylaşılmaz
IZGARA = (os.getenv("KAYSERI_IZGARA") or "0") == "1"      # 0: @nehaberozet ana ızgarasında görünmez, Reels sekmesinde durur
DRY_RUN = os.getenv("DRY_RUN", "0") == "1"
DOSYALAR = ("kayseri.mp4", "kayseri_kapak.jpg", "aciklama.txt", "bilgi.json")
_DAL = re.compile(r"<!-- dal:(kayseri-onay-\d+) -->")


def _simdi():
    return datetime.datetime.now(haber.TR)


def _konu_yaz(no, metin, kapat=False):
    insta._gh("POST", f"issues/{no}/comments", "yorum", json={"body": metin})
    if kapat:
        insta._gh("PATCH", f"issues/{no}", "konu kapatma", json={"state": "closed"})


def _dal_sil(dal):
    insta._gh("DELETE", f"git/refs/heads/{dal}", "onay dalı silme")


def _eskileri_kapat():
    for k in insta._gh("GET", "issues", "konular", params={"labels": ETIKET, "state": "open", "per_page": 50}):
        m = _DAL.search(k.get("body") or "")
        if not m or _simdi() - datetime.datetime.fromisoformat(k["created_at"].replace("Z", "+00:00")) < datetime.timedelta(hours=OMUR_SAAT):
            continue
        try:
            _dal_sil(m[1])
        except Exception as e:
            print("[onay] dal silinemedi:", str(e)[:120])
        _konu_yaz(k["number"], "Haber eskidi, paylaşılmadan kapatıldı.", True)


def hazirla():
    if not DRY_RUN:
        _eskileri_kapat()
    s = haber.main()
    if not s:
        return
    if DRY_RUN:
        return print("[onay] DRY_RUN: konu açılmadı")
    dal, depo = f"{ETIKET}-{os.environ['GITHUB_RUN_ID']}", insta.GH_REPO
    insta._gh("POST", "git/refs", "onay dalı açma", json={"ref": f"refs/heads/{dal}", "sha": os.environ["GITHUB_SHA"]})
    try:
        for ad in DOSYALAR:
            with open(f"{haber.CIKTI}/{ad}", "rb") as f:
                insta._gh("PUT", f"contents/onay/{ad}", "onay dosyası", json={
                    "message": "Kayseri onay dosyası", "branch": dal, "content": base64.b64encode(f.read()).decode()})
        adres = f"https://github.com/{depo}/raw/{dal}/onay/"
        k = insta._gh("POST", "issues", "onay konusu", json={"title": f"Kayseri onayı: {s['baslik']}", "labels": [ETIKET], "assignees": [depo.split("/")[0]], "body": "\n\n".join([
            f"@{depo.split('/')[0]} paylaşmam için bu konuya **Gönder** yaz, istemiyorsan **Geç** yaz. Onaylarsan @\u200bnehaberozet sayfasında hem ortak Reels hem hikâye olarak çıkar. Cevap gelmezse {OMUR_SAAT} saat sonra silinir.",
            f"**[Videoyu aç]({adres}kayseri.mp4)**", f"![kapak]({adres}kayseri_kapak.jpg)", "**Açıklama**\n\n```\n" + s["metin"].replace("```", "") + "\n```",
            "**Haberin kaynakları**\n\n" + "\n".join(f"- {x}" for x in s["kaynaklar"]), f"<!-- dal:{dal} -->"])})
    except Exception:
        _dal_sil(dal)
        raise
    print(f"[onay] konu açıldı: #{k['number']}")


def cevap_anla(metin):
    """Yalnız ilk satır ve yalnız tek kelime sayılır; "Gönderme", "şunu düzelt sonra gönder" gibi yazılar onay değildir."""
    ilk = next((s for s in (metin or "").splitlines() if s.strip()), "")
    ilk = re.sub(r"[\s.!*]+", " ", ilk.replace("İ", "i").replace("I", "ı").lower()).strip()
    return {"gönder": "gonder", "gonder": "gonder", "geç": "gec", "gec": "gec"}.get(ilk)


def cevap():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        o = json.load(f)
    konu, yorum = o["issue"], o["comment"]
    m = _DAL.search(konu.get("body") or "")
    if (yorum["user"]["login"] != o["repository"]["owner"]["login"] or konu["user"]["login"] != "github-actions[bot]" or konu["state"] != "open"
            or not m or ETIKET not in [e["name"] for e in konu["labels"]]):
        return print("[onay] bu yorum onay sayılmaz")
    karar, dal, no = cevap_anla(yorum["body"]), m[1], konu["number"]
    if not karar:
        return _konu_yaz(no, "Anlamadım, bir şey yapmadım. Paylaşmam için yalnız **Gönder**, silmem için yalnız **Geç** yaz.")
    klasor = haber.CIKTI
    os.makedirs(klasor, exist_ok=True)
    sha = insta._gh("GET", f"git/ref/heads/{dal}", "onay dalı")["object"]["sha"]
    if karar == "gonder":
        for ad in DOSYALAR:
            j = insta._gh("GET", f"contents/onay/{ad}", "onay dosyası", params={"ref": dal})
            r = requests.get(j["download_url"], timeout=120)
            r.raise_for_status()
            with open(f"{klasor}/{ad}", "wb") as f:
                f.write(r.content)
    if DRY_RUN:
        return print(f"[onay] DRY_RUN: karar {karar}, paylaşılmadı")
    _dal_sil(dal)                                         # önce dalı sil: aynı video ikinci "Gönder"le bir daha çıkmasın
    if karar == "gec":
        return _konu_yaz(no, "Tamam, paylaşılmadı.", True)
    with open(f"{klasor}/bilgi.json", encoding="utf-8") as f:
        yas = _simdi() - datetime.datetime.fromisoformat(json.load(f)["t"])
    if yas > datetime.timedelta(hours=OMUR_SAAT):
        return _konu_yaz(no, "Haber eskidiği için paylaşmadım.", True)
    with open(f"{klasor}/aciklama.txt", encoding="utf-8") as f:
        metin = f.read()
    try:
        cid = ortak_yukle(f"{klasor}/kayseri.mp4", f"{klasor}/kayseri_kapak.jpg", metin)
    except Exception as e:                                # henüz yayınlanmadı: dal geri gelir, tekrar denenebilir
        insta._gh("POST", "git/refs", "onay dalı geri", json={"ref": f"refs/heads/{dal}", "sha": sha})
        _konu_yaz(no, f"Instagram videoyu almadı, paylaşılmadı. Tekrar denemek için **Gönder** yaz.\n\n`{insta._gizle(e)[:200]}`")
        raise
    try:
        mid = insta._check(requests.post(f"{insta.API}/{insta._user_id()}/media_publish", timeout=90,
                                         data={"creation_id": cid, "access_token": insta.IG_TOKEN}), "yayınlama")["id"]
    except Exception as e:                                # yayınlanmış da olabilir: kendiliğinden tekrar deneme
        _konu_yaz(no, f"Yayınlama cevabı gelmedi; paylaşılmış olabilir, @nehaberozet Reels sekmesine bak. Tekrar denemedim.\n\n`{insta._gizle(e)[:200]}`", True)
        raise
    link = ""
    try:
        link = requests.get(f"{insta.API}/{mid}", timeout=30, params={"fields": "permalink", "access_token": insta.IG_TOKEN}).json().get("permalink", "")
    except Exception:
        pass
    print(f"[onay] ✅ ortak Reels paylaşıldı (medya id: {mid})")
    try:                                                  # Reels çıktı: aynı onayla hikâye de çıkar (Serdar, 27 Ara 2026); olmazsa Reels durur
        hikaye(f"{klasor}/kayseri.mp4")
        ek = "Hikâye olarak da paylaşıldı."
    except Exception as e:
        print("[onay] hikâye olmadı:", insta._gizle(e)[:250])
        ek = "Hikâye paylaşılamadı, istersen gönderiden elle ekleyebilirsin."
    _konu_yaz(no, f"Paylaşıldı, @\u200b{haber.HESAP} sayfasına ortaklık daveti gitti. {ek} {link}", True)


def hikaye(video):
    """Aynı videoyu @nehaberozet hikâyesi yapar, Kayseri sayfasını etiketler (onlar da kendi hikâyesine ekleyebilsin).
    Yalnız Reels yayınlandıktan SONRA çağrılır. Dönüş: (medya id, etiketlendi mi)."""
    uid, son = insta._user_id(), None
    for etiketli in (True, False):                        # etiket kabul edilmezse hikâye etiketsiz çıkar
        veri = {"media_type": "STORIES", "upload_type": "resumable", "access_token": insta.IG_TOKEN}
        if etiketli:
            veri["user_tags"] = json.dumps([{"username": haber.HESAP}])
        try:
            j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "hikâye")
            with open(video, "rb") as f:
                r = requests.post(j.get("uri") or f"{insta.RUPLOAD}/{j['id']}", data=f.read(), timeout=300, headers={
                    "Authorization": f"OAuth {insta.IG_TOKEN}", "offset": "0", "file_size": str(os.path.getsize(video))})
            insta._check(r, "hikâye video yükleme")
            insta._wait(j["id"], 60, 5)
        except Exception as e:                            # henüz yayınlanmadı: etiketsiz yeniden denenebilir
            son = e
            print("[onay] hikâye hazırlanamadı:", insta._gizle(e)[:250])
            continue
        mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=90,
                                         data={"creation_id": j["id"], "access_token": insta.IG_TOKEN}), "hikâye yayınlama")["id"]
        print(f"[onay] ✅ hikâye paylaşıldı (medya id: {mid}, etiket {'var' if etiketli else 'yok'})")
        return mid, etiketli
    raise son


def ortak_yukle(video, kapak, metin):
    """Ortak davetli Reels kapsayıcısı; yayınlamaz. Davet kurulamazsa hata verir: haber ortaksız paylaşılmaz."""
    uid = insta._user_id()
    veri = {"media_type": "REELS", "upload_type": "resumable", "caption": metin, "share_to_feed": "true" if IZGARA else "false",
            "collaborators": json.dumps([haber.HESAP]), "access_token": insta.IG_TOKEN}
    try:
        veri["cover_url"] = insta.upload_public(kapak)
    except Exception as e:
        print("[onay] kapak yüklenemedi, videodan kare seçilecek:", insta._gizle(e)[:160])
        veri["thumb_offset"] = "3000"
    try:
        j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "ortak Reels")
        with open(video, "rb") as f:
            r = requests.post(j.get("uri") or f"{insta.RUPLOAD}/{j['id']}", data=f.read(), timeout=300, headers={
                "Authorization": f"OAuth {insta.IG_TOKEN}", "offset": "0", "file_size": str(os.path.getsize(video))})
        insta._check(r, "video yükleme")
        insta._wait(j["id"], 60, 5)
    except Exception as e:
        print("[onay] doğrudan yükleme olmadı, linkle deneniyor:", insta._gizle(e)[:200])
        veri.pop("upload_type")
        veri["video_url"] = insta.upload_video(video)
        j = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=veri), "ortak Reels (link)")
        insta._wait(j["id"], 60, 5)
    return j["id"]


if __name__ == "__main__":
    {"hazirla": hazirla, "cevap": cevap}[sys.argv[1]]()
