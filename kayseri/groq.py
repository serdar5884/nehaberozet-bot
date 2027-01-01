"""Gemini'nin güçlü modelleri son denetime cevap vermezse yedek denetleyici: Groq (ücretsiz plan).

Anahtar: GitHub Secrets -> GROQ_API_KEY. Anahtar yoksa ya da Groq da cevap vermezse eskisi gibi: paylaşım yok.
Son denetimin yedeği; Gemini yazamazsa yedek yazar da olur (kayseri/yedek.py).
"""
import json
import os
import time

import requests

from kayseri import gemini

API = "https://api.groq.com/openai/v1/chat/completions"
MODELLER = [m.strip() for m in os.getenv("GROQ_DENETLEYEN", "openai/gpt-oss-120b,qwen/qwen3.8-27b").split(",")]


def sor(istek, modeller=None, cikti=2500, dusunme="medium", bekleme=1):
    """istek: metin. JSON cevap. Olmazsa gemini.SinirDoldu (çağıran yer bunu zaten karşılıyor)."""
    anahtar = os.getenv("GROQ_API_KEY", "").strip()
    if not anahtar:
        raise gemini.SinirDoldu("Gemini cevap vermedi, GROQ_API_KEY yok")
    son = ""
    for model in modeller or MODELLER:
        veri = {"model": model, "messages": [{"role": "user", "content": istek}], "temperature": 0,
                "response_format": {"type": "json_object"}, "max_completion_tokens": cikti}
        if model.startswith("openai/gpt-oss"):
            veri["reasoning_effort"] = dusunme
        for deneme in range(bekleme + 1):
            t0 = time.time()
            try:
                r = requests.post(API, timeout=60, headers={"Authorization": f"Bearer {anahtar}"}, json=veri)
            except requests.RequestException as e:
                son = f"{model}: {type(e).__name__}"
                print(f"[groq] {son}")
                break
            if r.status_code == 429 and deneme < bekleme:     # dakikalık sınır: söylenen süre kısaysa bekle
                try:
                    bekle = float(r.headers.get("retry-after") or 0)
                except ValueError:
                    bekle = 0
                if 0 < bekle <= 70:
                    print(f"[groq] {model}: dakikalık sınır, {bekle:.0f} sn bekleniyor")
                    time.sleep(bekle + 1)
                    continue
            if not r.ok:
                son = f"{model}: {r.status_code} {gemini._hata(r)}"
                print(f"[groq] {son}")
                break
            try:
                j = r.json()
                v = json.loads(j["choices"][0]["message"]["content"])
                assert isinstance(v, dict)
            except Exception as e:
                son = f"{model}: cevap okunamadı ({type(e).__name__})"
                print(f"[groq] {son}")
                break
            u = j.get("usage", {})
            gemini.KULLANIM.append((model, u.get("prompt_tokens", 0), u.get("completion_tokens", 0)))
            print(f"[groq] {model}: {time.time() - t0:.0f} sn")
            return v
    raise gemini.SinirDoldu(son or "Groq cevap vermedi")
