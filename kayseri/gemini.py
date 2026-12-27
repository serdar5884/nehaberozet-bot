"""Gemini (ücretsiz katman) ile haber seçme/yazma. Sınır dolarsa ya da hata olursa hiçbir şey paylaşılmaz; Claude'a dönülmez.

Anahtar: GitHub Secrets -> GEMINI_API_KEY (Google AI Studio'da faturalandırması KAPALI bir projeden).
"""
import json
import os
import time

import requests

API = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
YAZAN = [m.strip() for m in os.getenv("GEMINI_YAZAN", "gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3.8-flash").split(",")]
DENETLEYEN = [m.strip() for m in os.getenv("GEMINI_DENETLEYEN", "gemini-3.6-flash,gemini-3.5-flash-lite,gemini-3.8-flash").split(",")]
HIZLI = ["gemini-3.5-flash-lite", "gemini-3.6-flash"]      # ilk denetim: ucuz ve çabuk eler
GUCLU = ["gemini-3.6-flash", "gemini-3.8-flash"]           # son denetim: cevap vermezse haber paylaşılmaz
_KUSKUN = set()        # bu çalışmada zaman aşımına uğrayan / yoğun olan modeller: bir daha beklenmez
KULLANIM = []          # (model, girdi token, çıktı token)


class SinirDoldu(RuntimeError):
    pass


def sor(istek, modeller):
    """istek: metin ya da Gemini parça listesi (yazı + resim). JSON cevap. Modeller sırayla denenir (sınırı dolan / kapatılan model atlanır); hiçbiri olmazsa SinirDoldu."""
    anahtar = os.getenv("GEMINI_API_KEY", "").strip()
    if not anahtar:
        raise SinirDoldu("GEMINI_API_KEY yok")
    son = ""
    for model in sorted(modeller, key=lambda m: m in _KUSKUN):       # sıra korunur, takılan modeller sona geçer
        for deneme in range(2):
            t0 = time.time()
            try:
                r = requests.post(API.format(model), timeout=40, headers={"x-goog-api-key": anahtar}, json={
                    "contents": [{"role": "user", "parts": [{"text": istek}] if isinstance(istek, str) else istek}],
                    "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 8192, "thinkingConfig": {"thinkingLevel": "low"}}})
            except requests.RequestException as e:
                son = type(e).__name__
                print(f"[gemini] {model}: {son} ({time.time() - t0:.0f} sn)")
                _KUSKUN.add(model)
                break                                        # cevap vermeyen modelde bekleme, sıradakine geç
            if r.status_code in (429, 403, 404, 400):       # sınır dolu / model yok: sıradaki model
                son = f"{model}: {r.status_code} {_hata(r)}"
                print(f"[gemini] {son}")
                break
            if not r.ok:
                son = f"{model}: {r.status_code}"
                print(f"[gemini] {son}")
                _KUSKUN.add(model)
                time.sleep(4)
                continue
            print(f"[gemini] {model}: {time.time() - t0:.0f} sn")
            j = r.json()
            u = j.get("usageMetadata", {})
            KULLANIM.append((model, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)))
            try:
                t = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"] if not p.get("thought"))
                v = json.loads(t[min(i for i in (t.find("{"), t.find("[")) if i >= 0):max(t.rfind("}"), t.rfind("]")) + 1])
                return {"olaylar": v} if isinstance(v, list) else v
            except Exception as e:
                son = f"{model}: cevap okunamadı ({type(e).__name__})"
                print(f"[gemini] {son}")
    raise SinirDoldu(son or "cevap yok")


def _hata(r):
    try:
        return str(r.json()["error"]["message"])[:140]
    except Exception:
        return ""
