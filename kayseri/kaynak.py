"""Kayseri haberlerini toplar, eler ve kaç güvenilir kaynakta geçtiğine bakar. Yapay zekâ kullanmaz.

Akış: haber akışları -> yalnız Kayseri + yalnız son saatler -> rutin/uygunsuz konuları ele -> aynı olayı birleştir
      -> en az 2 ayrı sitede geçen haberler "doğrulanmış" sayılır (31 Ara 2026: resmi/ulusal şartı kaldırıldı, Serdar);
         resmi kurum ya da ulusal ajans/gazetede de geçenler sıralamada önce gelir. Metin/Gemini denetimleri aynen sürer.
"""
import concurrent.futures
import datetime
import html
import re
import urllib.parse

import feedparser
import requests

from okul_tatil import GUVENILIR_ALAN, guvenilir_site

TR = datetime.timezone(datetime.timedelta(hours=3))
UA = {"User-Agent": "Mozilla/5.0 (compatible; NeHaberOzetBot/1.0; RSS reader)", "Accept-Language": "tr-TR,tr"}
ILCELER = ("Akkışla Bünyan Develi Felahiye Hacılar İncesu Kocasinan Melikgazi Özvatan Pınarbaşı Sarıoğlan Sarız Talas "
           "Tomarza Yahyalı Yeşilhisar").split()


def _google(q):
    return "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=tr&gl=TR&ceid=TR:tr"


def _bing(q):
    return "https://www.bing.com/news/search?q=" + urllib.parse.quote(q) + "&format=rss&setlang=tr&qft=sortbydate%3d%221%22"


# (ad, adres). Çalışmayan adres atlanır. "Google"/"Bing" sonuçlarında gerçek kaynak adı haberin kendisinden alınır.
AKISLAR = [
    ("Google", _google("Kayseri when:1d")),
    ("Google", _google("Kayseri son dakika when:1d")),
    ("Google", _google("Kayseri (site:iha.com.tr OR site:dha.com.tr OR site:aa.com.tr OR site:trthaber.com) when:1d")),
    ("Google", _google("Kayseri Valiliği OR \"Kayseri Büyükşehir\" when:1d")),
    # resmi siteler (valilik, belediyeler, emniyet) ve ulusal gazetelerin Kayseri haberleri: doğrulanan haber artsın
    ("Google", _google("site:kayseri.gov.tr OR site:kayseri.bel.tr OR site:melikgazi.bel.tr OR site:kocasinan.bel.tr "
                       "OR site:talas.bel.tr OR site:kayseri.pol.tr when:2d")),
    ("Google", _google("Kayseri (site:sabah.com.tr OR site:hurriyet.com.tr OR site:milliyet.com.tr OR site:ntv.com.tr "
                       "OR site:cnnturk.com OR site:haberturk.com OR site:sozcu.com.tr OR site:ahaber.com.tr) when:1d")),
    ("Bing", _bing("Kayseri")),
    ("Bing", _bing("Kayseri son dakika")),
    ("AA", "https://www.aa.com.tr/tr/rss/default?cat=guncel"),
    ("TRT Haber", "https://www.trthaber.com/gundem_articles.rss"),
    ("Habertürk", "https://www.haberturk.com/rss"),
    ("Kaytürk Haber", "https://kayturkhaber.com/feed/"),
]
# RSS'i olmayan ajansların Kayseri sayfaları: (ad, sayfa, haber linki deseni). Tarih ve metin haberin kendisinden okunur.
LISTELER = [
    ("İHA", "https://www.iha.com.tr/kayseri-haberleri", r'href="((?:https://www\.iha\.com\.tr)?/kayseri-haberleri/[a-z0-9-]+-\d+/?)"'),
    ("DHA", "https://www.dha.com.tr/kayseri-haber/", r'href="((?:https://www\.dha\.com\.tr)?/yerel-haberler/kayseri/[a-z0-9-]+-\d+/?)"'),
    ("Milliyet", "https://www.milliyet.com.tr/yerel-haberler/kayseri/",
     r'href="((?:https://www\.milliyet\.com\.tr)?/yerel-haberler/kayseri/[a-z0-9-]+-\d+/?)"'),
    ("Hürriyet", "https://www.hurriyet.com.tr/yerel-haberler/kayseri/",
     r'href="((?:https://www\.hurriyet\.com\.tr)?/yerel-haberler/kayseri/[a-z0-9-]+-\d+/?)"'),
]
RESMI = re.compile(r"(^|\.)(gov\.tr|bel\.tr|edu\.tr)$")
# Paylaşılmayacak konular: rutin listeler, tören/ziyaret, siyaset, reklam/ilan, intihar, cinsel suç, tek kişilik vefat ilanı
ATLA = re.compile(
    r"nöbetçi eczane|vefat eden|vefat etti|son yolculuğ|taziye|döviz|altın fiyat|hava durumu|sağanak|gazete manşet|yerel gazete|burç|"
    r"namaz vakit|iftar|canlı izle|hangi kanalda|muhtemel 11|maç önü|iddaa|ihale|satılık|kiralık|iş ilanı|personel alımı|"
    r"ziyaret et|ziyaretinde bulun|kabul etti|hayırlı olsun|kutla|tören|plaket|imza günü|mesaj yayım|kısa kısa|"
    r"ak parti|akp|chp|mhp|dem parti|i̇yi parti|iyi parti|yeni parti|zafer partisi|yeniden refah|saadet|milletvekili|il başkan|"
    r"intihar|kendini as|canına kıy|taciz|tecavüz|istismar|fuhuş|cinsel|röportaj|köşe yazı|sponsor", re.I)


def kucuk(t):
    return (t or "").replace("İ", "i").replace("I", "ı").lower()


def sade(t):
    t = kucuk(t)
    for a, b in zip("ığüşöçâîû", "igusocaiu"):
        t = t.replace(a, b)
    return t


def temiz(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


_KAYSERI = re.compile(r"(?<![a-zçğıöşü])(kayseri(?!spor kulüb)|" + "|".join(kucuk(x) for x in ILCELER if x not in ("Hacılar", "Pınarbaşı", "Develi", "İncesu"))
                      + r")")


def kayseri_mi(metin):
    """Kayseri ya da başka ilde aynı adı taşımayan bir ilçesi geçiyor mu."""
    return bool(_KAYSERI.search(kucuk(metin)))


def _alan(url):
    return re.sub(r"^www\.", "", urllib.parse.urlparse(url or "").netloc.lower())


def tur(ad, alan):
    """resmi | ulusal | yerel"""
    if RESMI.search(alan):
        return "resmi"
    if any(alan == a or alan.endswith("." + a) for a in GUVENILIR_ALAN if a != "gov.tr") or (guvenilir_site(ad) and "kayseri" not in kucuk(ad)):
        return "ulusal"
    return "yerel"


def _tarih(e):
    for k in ("published_parsed", "updated_parsed"):
        if e.get(k):
            d = datetime.datetime(*e[k][:6], tzinfo=datetime.timezone.utc)
            return d.astimezone(TR)
    return None


def topla(saat, simdi=None):
    """Son `saat` saatin Kayseri haberleri. Tarihi okunamayan haber hiç alınmaz (eski haber sızmasın)."""
    simdi = simdi or datetime.datetime.now(TR)
    out, gorulen = [], set()
    for ad, url in AKISLAR:
        try:
            r = requests.get(url, headers=UA, timeout=15)
            r.raise_for_status()
            girdiler = feedparser.parse(r.content).entries
        except Exception as e:
            print(f"[kaynak] {ad} okunamadı: {str(e)[:90]}")
            continue
        n = 0
        for e in girdiler:
            baslik, ozet, link, site_ad = temiz(e.get("title")), temiz(e.get("summary")), e.get("link", ""), ad
            alan = _alan(link)
            if ad == "Google":
                src = e.get("source") or {}
                site_ad, alan = temiz(src.get("title", "")), _alan(src.get("href", ""))
                baslik = re.sub(r"\s+-\s+" + re.escape(site_ad) + r"$", "", baslik)
                ozet, link = "", ""                      # Google linki yönlendirme; metin başka akıştan okunur
            elif ad == "Bing":
                link = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url", [link])[0]
                alan, site_ad = _alan(link), temiz(e.get("news_source") or "") or _alan(link)
            t = _tarih(e)
            if not baslik or not t or not (simdi - datetime.timedelta(hours=saat) <= t <= simdi + datetime.timedelta(minutes=10)):
                continue
            if not kayseri_mi(baslik + " " + ozet[:400]) or (alan, baslik) in gorulen:
                continue
            gorulen.add((alan, baslik))
            n += 1
            out.append({"baslik": baslik, "ozet": ozet[:700], "site": site_ad, "alan": alan, "link": link, "t": t, "tur": tur(site_ad, alan)})
        print(f"[kaynak] {ad}: {len(girdiler)} girdi, {n} yeni Kayseri haberi")
    for ad, sayfa, desen in LISTELER:
        ek = [x for x in _liste(ad, sayfa, desen) if simdi - datetime.timedelta(hours=saat) <= x["t"] <= simdi + datetime.timedelta(minutes=10)]
        print(f"[kaynak] {ad} Kayseri sayfası: {len(ek)} yeni haber")
        out += ek
    kalan = [x for x in out if not ATLA.search(kucuk(x["baslik"]))]
    print(f"[kaynak] toplam {len(out)}, rutin/uygunsuz konu elenince {len(kalan)}")
    return kalan


_BOS = set("kayseri kayse son dakika haber haberi ile icin olan oldu sonra gore bir ve da de iddia iste video foto".split())


def _iz(t):
    return {w[:5] for w in re.findall(r"[a-z0-9]{3,}", sade(t)) if w not in _BOS and w[:5] not in _BOS}


def benzer(a, b):
    a, b = _iz(a), _iz(b)
    return len(a & b) / max(1, min(len(a), len(b))) if min(len(a), len(b)) >= 2 else 0


def olaylar(haberler):
    """Aynı olayı anlatan haberleri birleştirir; doğrulanmış olayları (en çok kaynaklı başta) döndürür."""
    gruplar = []
    for h in sorted(haberler, key=lambda x: x["t"]):
        en, puan = None, 0
        for g in gruplar:
            p = max(benzer(h["baslik"], x["baslik"]) for x in g)
            if p > puan:
                en, puan = g, p
        if puan >= 0.5 and max(len(_iz(h["baslik"]) & _iz(x["baslik"])) for x in en) >= 2:
            en.append(h)
        else:
            gruplar.append([h])
    out = []
    for g in gruplar:
        siteler = {x["alan"] or x["site"]: x for x in g}
        turler = [x["tur"] for x in siteler.values()]
        guclu = "resmi" in turler or "ulusal" in turler
        out.append({"haberler": g, "siteler": sorted({x["site"] for x in g}), "ilk": min(x["t"] for x in g), "son": max(x["t"] for x in g),
                    "dogru": len(siteler) >= 2, "guclu": guclu, "n": len(siteler)})
    return sorted(out, key=lambda o: (-o["dogru"], -o["guclu"], -o["n"], -o["son"].timestamp()))


def _sayfa(url):
    """(başlık, yayın zamanı, gövde metni). Okunamazsa ("", None, "")."""
    try:
        r = requests.get(url, headers=UA, timeout=12)
        r.raise_for_status()
        s = r.content.decode(r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else "utf-8", "replace")
    except Exception as e:
        print(f"[metin] {_alan(url)} okunamadı: {str(e)[:80]}")
        return "", None, ""
    m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', s) or re.search(r'property="article:published_time"\s+content="([^"]+)"', s)
    t = None
    if m:
        try:
            t = datetime.datetime.fromisoformat(m.group(1).strip().replace("Z", "+00:00"))
            t = (t if t.tzinfo else t.replace(tzinfo=TR)).astimezone(TR)
        except ValueError:
            pass
    b = re.search(r'property="og:title"\s+content="([^"]+)"', s) or re.search(r"(?is)<h1[^>]*>(.*?)</h1>", s)
    govde = re.search(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)*)"', s)
    g = re.sub(r"(?is)<(script|style|nav|footer|header|aside|form)\b.*?</\1>", " ", s)
    p = [temiz(x) for x in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", g)]
    p = [x for x in dict.fromkeys(p) if len(x) > 40 and not re.search(r"çerez|abone|tüm hakları|yorum yap|kvkk|copyright|©", x, re.I)]
    metin = " ".join(p)
    if govde and len(metin) < 200:
        metin = temiz(govde.group(1).replace("\\n", " ").replace('\\"', '"'))
    return temiz(b.group(1)) if b else "", t, metin[:2500]


EN_ESKI_SAAT = 18      # olay ilk kez bundan önce haber olduysa güncel sayılmaz (ertesi gün devam haberi gelse bile)


def eskileri_ele(O, simdi):
    """İlk haberi EN_ESKI_SAAT'ten eski olan olayları çıkarır; hangilerinin elendiği kayda yazılır."""
    sinir = simdi - datetime.timedelta(hours=EN_ESKI_SAAT)
    for o in (o for o in O if o["ilk"] < sinir):
        print(f"[güncellik] eski, elendi (ilk haber {o['ilk']:%d.%m %H:%M}): {o['haberler'][-1]['baslik']}")
    return [o for o in O if o["ilk"] >= sinir]


def guncel_olaylar(saat, simdi):
    """Son `saat` saatte haberi çıkan, doğrulanmış ve güncel olaylar. İlk haberin zamanını bulmak için daha geriye de bakılır."""
    O = olaylar(topla(max(saat, EN_ESKI_SAAT + 18), simdi))
    yeni = simdi - datetime.timedelta(hours=saat)
    return eskileri_ele([o for o in O if o["dogru"] and o["son"] >= yeni], simdi)


def metin_oku(url):
    return _sayfa(url)[2]


def _liste(ad, sayfa, desen, en_cok=14):
    """Ajansın Kayseri sayfasındaki son haberler; her birinin tarihi ve metni kendi sayfasından."""
    try:
        r = requests.get(sayfa, headers=UA, timeout=15)
        r.raise_for_status()
    except Exception as e:
        print(f"[kaynak] {ad} Kayseri sayfası okunamadı: {str(e)[:80]}")
        return []
    linkler = [urllib.parse.urljoin(sayfa, x) for x in dict.fromkeys(re.findall(desen, r.text))][:en_cok]
    out = []
    with concurrent.futures.ThreadPoolExecutor(4) as h:
        for url, (b, t, m) in zip(linkler, h.map(_sayfa, linkler)):
            if b and t:
                out.append({"baslik": re.sub(r"\s+[|-]\s+(İHA|DHA|İhlas|Demirören|Kayseri Haberleri).*$", "", b), "ozet": m[:700], "site": ad,
                            "alan": _alan(url), "link": url, "t": t, "tur": tur(ad, _alan(url)), "metin": m})
    return out


def metin_ekle(olay, en_cok=3):
    """Olayın en fazla 3 ayrı sitesindeki metinleri okur (önce resmi ve ulusal)."""
    sira = {"resmi": 0, "ulusal": 1, "yerel": 2}
    olay["metinler"], gorulen = [], set()
    for h in sorted(olay["haberler"], key=lambda x: sira[x["tur"]]):
        if len(olay["metinler"]) >= en_cok:
            break
        if h["link"] and h["alan"] not in gorulen:
            gorulen.add(h["alan"])
            m = h.get("metin")
            if not m:
                _, t, m = _sayfa(h["link"])
                if t and t < olay["ilk"]:          # akıştaki saat yeni görünse de sayfa daha önce yayınlanmış
                    olay["ilk"] = t
            if len(m) < 120:
                m = h["ozet"]
            if len(m) >= 80 and kayseri_mi(h["baslik"] + " " + m):
                olay["metinler"].append({"site": h["site"], "tur": h["tur"], "saat": h["t"].strftime("%d.%m.%Y %H:%M"), "baslik": h["baslik"], "metin": m})
    return olay
