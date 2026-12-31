"""Kayseri videosu için serbest lisanslı gerçek fotoğraf (Wikimedia Commons). Haber sitesi / ajans fotoğrafı KULLANILMAZ.

Arama, lisans ve uygunluk süzgeci bot.py'dekiyle aynı; fotoğraflara Claude yerine Gemini (ücretsiz katman) bakar.
Uygun fotoğraf yoksa boş liste döner, video fotoğrafsız çıkar.
"""
import json
import os
import re
import types

import bot
from kayseri import gemini, kart, kaynak

EN_COK = 2
_KUTSAL = re.compile(r"cami|mosque|turbe|tomb|medrese|kilise|church|kulliye|mezarl|cemeter")
_GENEL = re.compile(r"^\s*kayseri(\s+(province|city|turkey|türkiye|ili|merkez))?\s*$", re.I)      # "Kayseri" diye aranırsa ilgisiz manzara çıkıyor

KIMLIK = """Haber metni: {metin}
Haberde adı geçen kişi: {ad}
Wikidata kayıtları: {adaylar}
Bu kayıtlardan hangisi haberdeki kişinin KENDİSİ? Meslek, ülke ve yaş haberle uyuşmalı; aynı adlı başka biri olabilir. Emin değilsen "yok" de.
SADECE JSON: {{"id": "Q..." ya da "yok"}}"""


# Mevsim denetimi: kış ve kar haberine yaz manzarası konmuştu (31 Ara, Tomarza yol kapanması).
_KAR = re.compile(r"\bkar(lı|la|da|dan|ı|ın)?\b|kar yağ|\btipi\b|buzlan|\bbuz(lu)?\b|\bçığ\b")
MEVSIM = """Bir haber videosuna arşiv fotoğrafı seçiliyor. Haber: {baslik}. Haberin ayı: {ay}. Fotoğrafa bak. SADECE JSON döndür:
{{"kar": fotoğrafta açıkça kar ya da buz görünüyor mu (true/false),
"manzara": fotoğraf açık arazi, doğa ya da köy manzarası mı (true/false),
"yaz": mevsimin kış OLMADIĞI belli mi: yeşil yapraklı ağaçlar, yeşil ya da sararmış tarlalar, yazlık giysi (true/false)}}"""


def _mevsim_uygun(dosya, k):
    """Kar/buz haberinde fotoğrafta kar görünmeli; kış aylarında yaz manzarası kullanılmaz. Cevap alınamazsa fotoğraf kullanılmaz."""
    metin = kaynak.kucuk(" ".join([k["baslik"], k["ozet"], k["ust"], k["vurgu"]]))
    kar_haberi, kis = bool(_KAR.search(metin)), k["tarih"].month in (12, 1, 2)
    if not (kar_haberi or kis):
        return True
    try:
        v = gemini.sor([{"text": MEVSIM.format(baslik=k["baslik"], ay=kart.AYLAR[k["tarih"].month - 1])},
                        {"inlineData": {"mimeType": "image/jpeg", "data": bot._kucuk_b64(dosya)}}], gemini.DENETLEYEN)
        v = (v.get("olaylar") or [v])[0]
        uygun = v.get("kar") is True if kar_haberi else not (v.get("yaz") is not False and v.get("manzara") is not False)
    except Exception as e:
        print(f"[foto] mevsim denetimi yapılamadı: {type(e).__name__} {str(e)[:100]}")
        return False
    print(f"[foto] mevsim: {'UYGUN' if uygun else 'ELENDİ'} (kar haberi {kar_haberi}, {v})")
    return uygun


def _gemini_cagri(client, icerik, max_tokens):
    """bot.foto_denetle'nin Claude çağrısının yerine geçer: aynı yazı ve resimler Gemini'ye gider."""
    parca = [{"text": x["text"]} if x["type"] == "text" else
             {"inlineData": {"mimeType": x["source"]["media_type"], "data": x["source"]["data"]}} for x in icerik]
    v = gemini.sor(parca, gemini.DENETLEYEN)
    v = v.get("olaylar", v) if isinstance(v, dict) else v
    metin = json.dumps(v if isinstance(v, list) else [v], ensure_ascii=False)
    return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=metin)],
                                 usage=types.SimpleNamespace(input_tokens=0, output_tokens=0))


def _denetle(m, adaylar):
    eski = bot._claude_call, bot.Anthropic
    bot._claude_call, bot.Anthropic = _gemini_cagri, lambda: None
    try:
        return bot.foto_denetle(m, adaylar)
    finally:
        bot._claude_call, bot.Anthropic = eski


def _kisi(ad, m):
    """Haberdeki kişinin kimliği Wikidata kaydından doğrulanmış, serbest lisanslı portresi."""
    api = "https://www.wikidata.org/w/api.php"
    r = bot._wget(api, timeout=20, params={"action": "wbsearchentities", "search": ad, "language": "tr", "uselang": "tr", "type": "item",
                                           "limit": 7, "format": "json"}).json().get("search", [])
    if not r:
        return []
    e = bot._wget(api, timeout=20, params={"action": "wbgetentities", "ids": "|".join(x["id"] for x in r), "props": "claims|descriptions",
                                           "languages": "tr|en", "format": "json"}).json().get("entities", {})
    aday = []
    for x in r:
        c = e.get(x["id"], {}).get("claims", {})
        deger = lambda p: [k["mainsnak"]["datavalue"]["value"] for k in c.get(p, []) if k["mainsnak"].get("datavalue")]
        if "Q5" in [v.get("id") for v in deger("P31") if isinstance(v, dict)]:
            d = e[x["id"]].get("descriptions", {})
            aday.append({"id": x["id"], "ad": x.get("label", ""), "tanim": " / ".join(v["value"] for v in d.values()),
                         "dogum": (deger("P569") or [{}])[0].get("time", "")[1:5], "foto": deger("P18")[:1], "riskli": bot._risky_woman(c)})
    if not aday:
        return []
    s = gemini.sor(KIMLIK.format(metin=m["metin"], ad=ad, adaylar=json.dumps([{k: v for k, v in a.items() if k in ("id", "ad", "tanim", "dogum")}
                                                                             for a in aday], ensure_ascii=False)), gemini.YAZAN).get("id")
    a = next((a for a in aday if a["id"] == s), None)
    print(f"[foto] kişi '{ad}': {a and a['tanim']} | fotoğraf {'var' if a and a['foto'] else 'yok'}")
    if not a or not a["foto"] or a["riskli"]:
        return []
    pg = next(iter(bot._wget("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "titles": "File:" + a["foto"][0], "prop": "imageinfo", "iiprop": "url|extmetadata|size", "iiurlwidth": 1280,
        "format": "json"}).json()["query"]["pages"].values()))
    ii = (pg.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata", {})
    lic = bot._meta(meta, "LicenseShortName")
    if not bot._free_license(lic) or bot._ajans_mi(meta) or min(ii.get("width", 0), ii.get("height", 0)) < 300:
        print(f"[foto] portre uygun değil: {lic} {ii.get('width')}x{ii.get('height')}")
        return []
    return bot._indir([{"tur": "kisi", "pageid": pg.get("pageid"), "info": ii, "ad": f"{ad} ({a['tanim']})", "aciklama": a["foto"][0],
                        "kaynak": bot._kaynak(meta, lic, pg.get("pageid"))}], 900, 1)


def bul(k, olay):
    """[{dosya, kart (künye), tam (künye + adres), ad}] en çok EN_COK fotoğraf. Hata olursa boş."""
    f = k.get("foto") or {}
    ham = kaynak.sade(" ".join(x["baslik"] + " " + x["metin"] for x in olay["metinler"]))
    m = {"baslik": k["baslik"], "metin": k["ozet"], "kategori": "Gündem", "turkiye": True, "yer": "",
         "gercek": [str(x) for x in f.get("yer") or [] if not _GENEL.match(str(x))][:3]}
    gecen, gorulen = [], set()
    try:
        for ad in [str(x) for x in f.get("kisi") or []][:2]:
            if all(w in ham for w in kaynak.sade(ad).split()):            # yalnız haberde adı geçen kişi
                gecen += _denetle(m, _kisi(ad, m))
        diger = bot.gercek_adaylari(m, 910, 4)
        for i, q in enumerate([str(x) for x in f.get("arama") or [] if not _GENEL.match(str(x))][:2]):
            diger += [a for a in bot.place_photo(q, 920 + i, 2) if a["pageid"] not in {d["pageid"] for d in diger}]
        gecen += _denetle(m, diger[:6])
    except Exception as e:
        print(f"[foto] arama tamamlanamadı: {type(e).__name__} {str(e)[:120]}")
    out = []
    for a in gecen:
        if a["pageid"] not in gorulen and os.path.exists(a["dosya"]) and (a.get("tur") == "kisi" or _mevsim_uygun(a["dosya"], k)):
            gorulen.add(a["pageid"])
            out.append({"dosya": a["dosya"], "ad": a.get("ad", ""), "yazi": f"{a.get('ad', '')} {a.get('aciklama', '')} {a.get('metin', '')}", **a["kaynak"]})
    if not _KUTSAL.search(ham):                                  # ilçe araması cami/türbe getirebiliyor: haberle ilgisi yoksa suç, kaza haberine konmaz
        out = [x for x in out if not _KUTSAL.search(kaynak.sade(x.pop("yazi")))]
    if out and re.search(r"district|province", out[0]["ad"], re.I):      # yalnız ilçe manzarası bulunduysa bir tane yeter
        out = out[:1]
    print(f"[foto] kullanılacak: {[(x['ad'], x['tam']) for x in out[:EN_COK]]}")
    return out[:EN_COK]
