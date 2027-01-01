"""Yedek yazar: Gemini haber yazamazsa (kota dolu / yoğun) Groq yazar. Gemini cevap veriyorsa hiçbir şey değişmez.

Groq ücretsiz planında dakikada 8 bin jeton var: yazara en çok 5 olay, olay başına 2 metin, metin başına 800 harf gider.
Groq yazdıysa: ilk denetim ikinci bir modelde (qwen), son denetim haber.py'deki gibi; kart cümleleri kodla da denetlenir.
"""
import json
import re

from kayseri import gemini, groq, haber

YAZAR = [groq.MODELLER[0]]
ILK_DENETCI = groq.MODELLER[1:]
EK = ("KART KURALI: her maddede \"ust\" + \"vurgu\" + \"alt\" sırayla okununca fiili olan TEK tam cümle olur, en az 4 sözcük. "
      "YANLIŞ: \"Araçlar / Alkol testi\", \"Ceza / Uygulandı\". DOĞRU: \"Sürücülere / alkol testi / yapıldı\".")
DURUM = {"groq_yazdi": False}
_sor, _kod = gemini.sor, haber.kod_denetimi


def kisalt(istek):
    """Yazım isteğini Groq'un dakikalık sınırına sığdırır (olay numaraları değişmez)."""
    bas, ayrac, olaylar = istek.partition("\nOLAYLAR:\n")
    if ayrac:                                                    # ilk seçme/yazma isteği
        L, son = json.JSONDecoder().raw_decode(olaylar)        # listeden sonra ek kurallar gelebilir (kural.py)
        L = L[:5]
        for o in L:
            o["metinler"] = [{**m, "metin": m["metin"][:800]} for m in o["metinler"][:2]]
        return bas.replace("SADECE JSON:", EK + "\nSADECE JSON:") + ayrac + json.dumps(L, ensure_ascii=False) + olaylar[son:]
    return istek[:9000] + "\n" + EK                              # düzeltme isteği


def sor(istek, modeller):
    try:
        v = _sor(istek, modeller)
        if modeller is gemini.YAZAN:
            DURUM["groq_yazdi"] = False
        return v
    except gemini.SinirDoldu:
        if not isinstance(istek, str):                           # fotoğraf denetimi: yedeği yok
            raise
        if modeller is gemini.YAZAN:
            print("[yedek] Gemini yazamadı, Groq yazıyor")
            v = groq.sor(kisalt(istek), modeller=YAZAR, cikti=3500, dusunme="low", bekleme=3)
            DURUM["groq_yazdi"] = True
            return v
        if modeller is gemini.HIZLI and DURUM["groq_yazdi"] and ILK_DENETCI:
            return groq.sor(istek, modeller=ILK_DENETCI, cikti=900, bekleme=3)
        raise


def kod_denetimi(k, olay, simdi):
    s = _kod(k, olay, simdi)
    if DURUM["groq_yazdi"]:
        for m in k.get("maddeler") or []:
            cumle = " ".join(str(m.get(a) or "") for a in ("ust", "vurgu", "alt")).split()
            yarim = cumle and re.search(r"(ma|me)(sı|si|ları|leri)$", cumle[-1])      # "... kullanmamaları": fiil eksik
            if len(cumle) < 4 or yarim:
                s.append(f"kart cümlesi kopuk: \"{' '.join(cumle)}\" — fiili olan, en az 4 sözcüklük tam cümle yaz")
    return s


gemini.sor = sor
haber.kod_denetimi = kod_denetimi
