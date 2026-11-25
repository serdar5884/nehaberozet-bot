"""
NeHaberÖzet — Instagram paylaşımı (Instagram API with Instagram Login)

Akış:  slaytlar (JPEG) -> imgbb'ye yükle (herkese açık link, 1 gün sonra silinir)
       -> Instagram'da carousel kapsayıcısı oluştur -> yayınla

Gerekli GitHub Secrets:
  IG_ACCESS_TOKEN   Instagram uzun süreli erişim anahtarı (60 gün geçerli)
  IMGBB_API_KEY     imgbb.com ücretsiz API anahtarı (görselleri geçici barındırmak için)
İsteğe bağlı:
  GH_PAT            GitHub token'ı (Secrets: Read and write). Varsa bot her gece
                    Instagram anahtarını yeniler ve GitHub'a kaydeder -> 60 gün sorunu biter.
"""
import base64
import os
import time

import requests

IG_TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()
IG_USER_ID = os.getenv("IG_USER_ID", "").strip()     # Unified login (sistem kullanıcısı) için gerekli
IMGBB_KEY = os.getenv("IMGBB_API_KEY", "").strip()
GH_PAT = os.getenv("GH_PAT", "").strip()
_VER = os.getenv("IG_API_VERSION", "v23.0")
# EAA... = Facebook/Unified login sistem kullanıcısı anahtarı (süresiz) -> graph.facebook.com
# IGAA... = Instagram login anahtarı (60 gün) -> graph.instagram.com
SYSTEM_TOKEN = IG_TOKEN.startswith("EAA")
API = ("https://graph.facebook.com/" if SYSTEM_TOKEN else "https://graph.instagram.com/") + _VER

BASE_TAGS = ["#haber", "#gündem", "#nehaberözet"]


def enabled():
    if not IG_TOKEN:
        print("[insta] IG_ACCESS_TOKEN yok -> Instagram atlandı")
        return False
    if not IMGBB_KEY:
        print("[insta] IMGBB_API_KEY yok -> Instagram atlandı")
        return False
    return True


# ---------------------------------------------------------------------------
def _check(r, what):
    try:
        j = r.json()
    except Exception:
        j = {}
    if not r.ok or "error" in j:
        raise RuntimeError(f"{what} başarısız: {r.status_code} {j.get('error', r.text[:300])}")
    return j


def upload_public(path):
    """Görseli imgbb'ye yükler, herkese açık doğrudan linkini döndürür (24 saat sonra silinir)."""
    with open(path, "rb") as f:
        data = {"key": IMGBB_KEY, "image": base64.b64encode(f.read()).decode(), "expiration": 86400}
    r = requests.post("https://api.imgbb.com/1/upload", data=data, timeout=60)
    return _check(r, "imgbb yükleme")["data"]["url"]


def _user_id():
    if IG_USER_ID:
        return IG_USER_ID
    if SYSTEM_TOKEN:
        raise RuntimeError("IG_USER_ID secret'ı eksik (Unified login anahtarı için gerekli)")
    r = requests.get(f"{API}/me", params={"fields": "user_id,username", "access_token": IG_TOKEN},
                     timeout=30)
    j = _check(r, "Instagram hesap bilgisi")
    print(f"[insta] hesap: @{j.get('username')}")
    return j.get("user_id") or j["id"]


def _wait(container_id, tries=20, delay=3):
    for _ in range(tries):
        r = requests.get(f"{API}/{container_id}",
                         params={"fields": "status_code", "access_token": IG_TOKEN}, timeout=30)
        st = _check(r, "durum sorgusu").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram medyayı işleyemedi: {st}")
        time.sleep(delay)
    raise RuntimeError("Instagram medya işleme zaman aşımı")


def _carousel_item(uid, path, n, tries=3):
    """Tek slayt. Instagram görseli imgbb'den çekemezse (hata 9004, geçici) bekleyip yeniden yükler.
    3 denemede olmazsa o slayt atlanır, karusel kalan slaytlarla paylaşılır."""
    for attempt in range(1, tries + 1):
        try:
            u = upload_public(path)
            if attempt > 1:
                time.sleep(5)          # imgbb'nin görseli dağıtması için kısa süre
            r = requests.post(f"{API}/{uid}/media", timeout=60, data={
                "image_url": u, "is_carousel_item": "true", "access_token": IG_TOKEN})
            cid = _check(r, f"{n}. slayt")["id"]
            _wait(cid)
            return cid, u
        except Exception as e:
            print(f"[insta] {n}. slayt deneme {attempt}/{tries} başarısız: {str(e)[:160]}")
            time.sleep(8 * attempt)
    print(f"[insta] ⚠️ {n}. slayt atlandı")
    return None, None


def publish_carousel(image_paths, caption):
    uid = _user_id()
    urls, children = [], []
    for n, p in enumerate(image_paths[:10], 1):
        cid, u = _carousel_item(uid, p, n)
        if cid:
            children.append(cid)
            urls.append(u)
    print(f"[insta] {len(children)}/{min(len(image_paths), 10)} slayt hazır")
    if not children:
        raise RuntimeError("hiçbir slayt Instagram'a yüklenemedi")
    if len(children) == 1:   # tek görsel: normal gönderi
        r = requests.post(f"{API}/{uid}/media", timeout=60, data={
            "image_url": urls[0], "caption": caption, "access_token": IG_TOKEN})
    else:
        r = requests.post(f"{API}/{uid}/media", timeout=60, data={
            "media_type": "CAROUSEL", "children": ",".join(children),
            "caption": caption, "access_token": IG_TOKEN})
    container = _check(r, "carousel oluşturma")["id"]
    _wait(container)
    r = requests.post(f"{API}/{uid}/media_publish", timeout=60,
                      data={"creation_id": container, "access_token": IG_TOKEN})
    mid = _check(r, "yayınlama")["id"]
    print(f"[insta] ✅ paylaşıldı (medya id: {mid})")
    return mid


def _publish(uid, data, what, tries=20, delay=3):
    r = requests.post(f"{API}/{uid}/media", timeout=120, data=dict(data, access_token=IG_TOKEN))
    container = _check(r, what)["id"]
    _wait(container, tries, delay)
    r = requests.post(f"{API}/{uid}/media_publish", timeout=60,
                      data={"creation_id": container, "access_token": IG_TOKEN})
    mid = _check(r, f"{what} yayınlama")["id"]
    print(f"[insta] ✅ {what} paylaşıldı (medya id: {mid})")
    return mid


def upload_video(path):
    """Videoyu geçici, herkese açık bir adrese yükler (Instagram oradan indirir). 1 saat sonra silinir."""
    errors = []
    try:
        with open(path, "rb") as f:
            r = requests.post("https://litterbox.catbox.moe/resources/internals/api.php", timeout=180,
                              data={"reqtype": "fileupload", "time": "1h"},
                              files={"fileToUpload": (os.path.basename(path), f, "video/mp4")})
        if r.ok and r.text.strip().startswith("https://"):
            return r.text.strip()
        errors.append(f"litterbox {r.status_code} {r.text[:100]}")
    except Exception as e:
        errors.append(f"litterbox {e}")
    try:
        with open(path, "rb") as f:
            r = requests.post("https://tmpfiles.org/api/v1/upload", timeout=180,
                              files={"file": (os.path.basename(path), f, "video/mp4")})
        url = r.json()["data"]["url"]
        return url.replace("tmpfiles.org/", "tmpfiles.org/dl/", 1).replace("http://", "https://")
    except Exception as e:
        errors.append(f"tmpfiles {e}")
    raise RuntimeError("video yüklenemedi: " + " | ".join(errors))


RUPLOAD = "https://rupload.facebook.com/ig-api-upload/" + _VER


def _reel_direct(uid, video_path, caption, cover_path=None):
    """Kabul Kapısı'ndaki yöntem: video doğrudan Instagram'ın sunucusuna yüklenir (aracı site yok)."""
    data = {"media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true"}
    if cover_path:
        data["cover_url"] = upload_public(cover_path)
    r = requests.post(f"{API}/{uid}/media", timeout=60, data=dict(data, access_token=IG_TOKEN))
    j = _check(r, "Reels kapsayıcısı")
    cid = j["id"]
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        r = requests.post(j.get("uri") or f"{RUPLOAD}/{cid}", data=f.read(), timeout=300, headers={
            "Authorization": f"OAuth {IG_TOKEN}", "offset": "0", "file_size": str(size)})
    _check(r, "video yükleme")
    print(f"[insta] video yüklendi ({size // 1024} KB), işleniyor...")
    _wait(cid, 60, 5)
    r = requests.post(f"{API}/{uid}/media_publish", timeout=60, data={"creation_id": cid, "access_token": IG_TOKEN})
    mid = _check(r, "Reels yayınlama")["id"]
    print(f"[insta] ✅ Reels paylaşıldı (medya id: {mid})")
    return mid


def publish_reel(video_path, caption, cover_path=None):
    """Reels: yeni kişilere ulaşmanın ana yolu. Akışta da görünür (share_to_feed).
    Önce doğrudan yükleme; olmazsa geçici dosya sitesi üzerinden."""
    uid = _user_id()
    try:
        return _reel_direct(uid, video_path, caption, cover_path)
    except Exception as e:
        print(f"[insta] doğrudan yükleme olmadı ({str(e)[:150]}), geçici site deneniyor")
    url = upload_video(video_path)
    print(f"[insta] video yüklendi: {url}")
    return _publish(uid, {"media_type": "REELS", "video_url": url, "caption": caption,
                          "share_to_feed": "true"}, "Reels", tries=60, delay=5)


def publish_story(image_path):
    return _publish(_user_id(), {"media_type": "STORIES", "image_url": upload_public(image_path)}, "Story")


# ---------------------------------------------------------------------------
# Paylaşım ve kaydetme çağrısı (Kabul Kapısı'ndaki "etiketle / gönder" çağrılarının haber versiyonu)
# Sade çağrı: "etiketle/yorum yap" gibi kalıplar Instagram'da etkileşim tuzağı sayılıp erişimi düşürebiliyor
CTA = "📌 Kaydet, sonra oku · 📤 Sevdiklerine gönder"
KAYNAK = []   # bot.py doldurur: bu gönderideki haberlerin kaynakları (AA, TRT Haber...)


def make_caption(head, items, tags, foot=CTA + "\n\nÖzet Haberler için Takip Et & 🔔 Bildirimleri Aç",
                 credits=(), bullet=True, question="", search=()):
    alltags = []
    for t in list(tags) + BASE_TAGS:
        if t.lower() not in [a.lower() for a in alltags]:
            alltags.append(t)
    items = list(items)
    while True:   # Instagram sınırı 2200: sığmazsa sondaki maddeler düşer, etiketler/kaynaklar korunur
        body = "\n\n".join(f"🔸 {i}" if bullet else i for i in items)
        parts = [head, f"💬 {question}" if question else "", body, foot]
        if credits:
            parts.append("\n".join(credits))
        if KAYNAK:
            parts.append("Kaynak: " + ", ".join(KAYNAK))
        if search:   # Instagram araması artık açıklamadaki kelimelere bakıyor
            parts.append("🔎 " + " · ".join(search))
        parts.append(" ".join(alltags[:5]))
        cap = "\n\n".join(p for p in parts if p)
        if len(cap) <= 2150 or len(items) <= 1:
            return cap[:2150]
        items.pop()


def refresh_token():
    """Instagram anahtarını yeniler (60 gün daha) ve GH_PAT varsa GitHub Secret'ını günceller."""
    if SYSTEM_TOKEN:
        return   # sistem kullanıcısı anahtarı süresiz, yenilemeye gerek yok
    if not GH_PAT:
        print("[insta] GH_PAT yok: Instagram anahtarını 60 günde bir elle yenilemen gerekir")
        return
    try:
        r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=30,
                         params={"grant_type": "ig_refresh_token", "access_token": IG_TOKEN})
        new = _check(r, "anahtar yenileme")["access_token"]
        from nacl import encoding, public   # PyNaCl
        repo = os.environ["GITHUB_REPOSITORY"]
        h = {"Authorization": f"Bearer {GH_PAT}", "Accept": "application/vnd.github+json"}
        k = requests.get(f"https://api.github.com/repos/{repo}/actions/secrets/public-key",
                         headers=h, timeout=30).json()
        box = public.SealedBox(public.PublicKey(k["key"].encode(), encoding.Base64Encoder()))
        enc = base64.b64encode(box.encrypt(new.encode())).decode()
        r = requests.put(f"https://api.github.com/repos/{repo}/actions/secrets/IG_ACCESS_TOKEN",
                         headers=h, json={"encrypted_value": enc, "key_id": k["key_id"]}, timeout=30)
        if r.status_code in (201, 204):
            print("[insta] 🔑 Instagram anahtarı yenilendi (60 gün daha geçerli)")
        else:
            print(f"[insta] anahtar GitHub'a kaydedilemedi: {r.status_code} {r.text[:200]}")
    except Exception as e:
        print(f"[insta] anahtar yenilenemedi: {e}")
