"""
Kar tatili: valiliklerin "eğitime ara verildi / okullar tatil" duyurularını haber akışlarından toplar,
Claude'a internette teyit ettirir ve kesinleşen illeri NeHaberÖzet tasarımıyla (sarı tema) Instagram'da hemen paylaşır.
Kaynak: bugunhavanasil projesindeki okul tatili modülü (aynı doğrulama kuralları).

- Sadece kesin ifadeler sayılır ("tatil edildi", "ara verildi", "okullar tatil" ...); "tatil mi?", "olacak mı",
  "tatil değil" gibi soru/olumsuz başlıklar sayılmaz.
- Hangi gün: metinde "yarın"/"bugün"/tarih varsa ona göre; yoksa 14:00'ten sonraki haber ertesi gün sayılır.
- Aynı gün için: ilk kart hemen; yeni iller eklendikçe güncel kart (en fazla 3 paylaşım, en az 3 yeni il ya da 2 saat).
  python okul_tatil.py [--cikti _okul] [--demo]   (DRY_RUN=1: kart üretir, paylaşmaz)
"""
import argparse, datetime, json, os, re, urllib.parse

from okul_yardim import PLAKA, http_get, tr_sira
import valilik_metin
import hava_okul  # okul tatili kararları ve teyidi Bugün hava nasıl botundan (claude_teyit artık kullanılmıyor)

TR = datetime.timezone(datetime.timedelta(hours=3))
DURUM = "okul_durum.json"
AYLAR = ["", "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# YALNIZCA büyük ulusal haber kuruluşları sayılır; küçük yerel siteler (yanlış/eski haber riski) dikkate alınmaz
GUVENILIR = ("anadolu ajansı", "aa.com.tr", "ntv", "habertürk", "haberturk", "cnn türk", "cnnturk", "hürriyet", "hurriyet",
             "milliyet", "sabah", "sözcü", "sozcu", "cumhuriyet", "trt haber", "trthaber", "yeni şafak", "yenisafak", "milli gazete",
             "posta", "dha", "demirören", "i̇ha", "iha", "türkiye gazetesi", "turkiyegazetesi", "a haber", "ahaber", "haber global",
             "haberglobal", "t24", "birgün", "karar", "ensonhaber", "en son haber", "gazete duvar", "bbc", "euronews", "dünya",
             "ekonomim", "star gazete", "takvim", "yeni akit", "tgrt", "show tv", "kanal d", "atv", "fanatik", "mynet", "internet haber")
GUVENILIR_ALAN = ("aa.com.tr", "ntv.com.tr", "haberturk.com", "cnnturk.com", "hurriyet.com.tr", "milliyet.com.tr", "sabah.com.tr",
                  "sozcu.com.tr", "cumhuriyet.com.tr", "trthaber.com", "yenisafak.com", "milligazete.com.tr", "posta.com.tr",
                  "dha.com.tr", "iha.com.tr", "turkiyegazetesi.com.tr", "ahaber.com.tr", "haberglobal.com.tr", "t24.com.tr",
                  "birgun.net", "karar.com", "ensonhaber.com", "gazeteduvar.com.tr", "bbc.com", "euronews.com", "ekonomim.com",
                  "star.com.tr", "takvim.com.tr", "yeniakit.com.tr", "atv.com.tr", "mynet.com", "internethaber.com", "gov.tr")


def guvenilir_site(ad):
    t = ad.replace("İ", "i").replace("I", "ı").lower().strip()
    return any(re.search(rf"(?<![a-zçğıöşü]){re.escape(k)}(?![a-zçğıöşü])", t) for k in GUVENILIR)


ARAMALAR = ["okullar tatil edildi", "eğitime ara verildi kar", "okullar tatil kar valilik", "yarın okullar tatil"]
KAYNAKLAR = [("Google Haberler", "https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=tr&gl=TR&ceid=TR:tr")
             for q in ARAMALAR] + [
    ("AA", "https://www.aa.com.tr/tr/rss/default?cat=guncel"),
    ("NTV", "https://www.ntv.com.tr/turkiye.rss"),
    ("Habertürk", "https://www.haberturk.com/rss/kategori/gundem.xml"),
]
KESIN = re.compile(r"(okul\w*|eğitim\w*|eğitim-öğretim\w*|ders\w*)[^.?!]{0,60}?(tatil edil\w*|ara veril\w*|tatil oldu|tatil ilan|"
                   r"yapılmayacak|iptal edil\w*)|okullar(da)? (\d+ gün )?tatil(?! mi)(?! m[ıi]\b)|kar tatili", re.I)
SORU_OLUMSUZ = re.compile(r"\bm[iıuü]\s*\?|\bm[iıuü]\b|olacak m|var m[ıi]|tatil değil|tatil yok|edilmedi|verilmedi|"
                          r"açıklama bekleniyor|merak ediliyor|son dakika mı", re.I)
# bir cümlede birden çok il varsa: ili geçen bölümde bu ifadeler varsa o il SAYILMAZ ("Kofçaz'da tatil, İstanbul'da karar yok")
BOLUM_OLUMSUZ = re.compile(r"karar yok|karar çıkmadı|açıklanmadı|bulunmuyor|tatil değil|tatil yok|okullar açık|eğitim devam|"
                           r"normal|bekleniyor|merak|\bm[iıuü]\b|\?", re.I)


def il_bul(metin):
    t = metin.replace("İ", "i").replace("I", "ı").lower()
    bulunan = []
    for il in PLAKA[1:]:
        k = il.replace("İ", "i").replace("I", "ı").lower()
        if re.search(rf"(?<![a-zçğıöşü]){re.escape(k)}(?=['’ ,.:;\-/]|da\b|de\b|ta\b|te\b|$|ın|in|un|ün|nın|nin|yı|yi)", t):
            bulunan.append(il)
    return bulunan


def ilceleri_bul(metin, il):
    """Başlıkta geçen, o ile ait ilçe adları (ör. "Kırklareli'nin Demirköy ve Vize ilçelerinde" -> [Demirköy, Vize])."""
    try:
        ilceler = json.load(open("ilceler.json", encoding="utf-8")).get(il, {})
    except Exception:
        return []
    t = metin.replace("İ", "i").replace("I", "ı").lower()
    bulunan = []
    for ilce in ilceler:
        k = ilce.replace("İ", "i").replace("I", "ı").lower()
        if k in ("merkez", il.replace("İ", "i").replace("I", "ı").lower()):
            continue
        # ay adıyla aynı ilçeler (Iğdır'ın "Aralık"ı): "8 Aralık" gibi tarih ifadeleri ilçe sayılmaz
        ay = r"(?<!\d )(?<!\d)" if k in AYLAR else ""
        m = re.search(rf"{ay}(?<![a-zçğıöşü]){re.escape(k)}(?=['’ ,.:;\-/]|da\b|de\b|ta\b|te\b|$|ve\b)", t)
        if m:
            bulunan.append((m.start(), ilce))
    return [x for _, x in sorted(bulunan)]


def ilceler_haberden(il, gun, simdi):
    """Başlıkta ilçe adı yoksa ("Konya'da 20 ilçede okullar tatil"): Bing Haberler'deki haberlerin metninden,
    hedef günün tarihini ya da yarın/bugün içeren ve karar bildiren paragraflardaki ilçe adları."""
    import html as _h
    gun_y = f"{gun.day} {AYLAR[gun.month]}"
    zaman = "yarın" if gun > simdi.date() else "bugün"
    q = urllib.parse.quote(f"{il} ilçelerinde okullar tatil {gun_y}")
    try:
        xml = http_get(f"https://www.bing.com/news/search?q={q}&format=rss&setlang=tr")
    except Exception as e:
        print("Bing alınamadı:", e)
        return []
    linkler = []
    for o in re.findall(r"<item\b[^>]*>(.*?)</item>", xml, re.S | re.I)[:8]:
        l = _etiket(o, "link")
        u = urllib.parse.parse_qs(urllib.parse.urlparse(l).query).get("url", [l])[0]
        if any(x in urllib.parse.urlparse(u).netloc for x in GUVENILIR_ALAN):
            linkler.append(u)
    sayac = {}
    for u in linkler[:6]:
        try:
            s = http_get(u)
        except Exception:
            continue
        s = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)
        for p in re.findall(r"(?is)<(?:p|li|h2|h3|strong)\b[^>]*>(.*?)</(?:p|li|h2|h3|strong)>", s):
            p = _h.unescape(re.sub(r"<[^>]+>", " ", p))
            pl = p.lower()
            if not re.search(r"ara veril|tatil edil", pl) or "taşımalı" in pl:
                continue
            # YALNIZCA hedef günün açıkça yazıldığı paragraflar ("7 Aralık"); tarihsiz paragraf eski günün kararı olabilir
            diger_tarih = re.search(r"\b\d{1,2}\s+(" + "|".join(AYLAR[1:]) + r")\b", pl)
            if gun_y not in pl and not (zaman in pl and not diger_tarih):
                continue
            if diger_tarih and gun_y not in pl:
                continue
            if re.search(r"edilmedi|yapılmadı|yapılmamıştır|bekleniyor|beklen|\bmı\b|\bmi\b|kısmi|kısmen|mahalle", pl):
                continue  # olumsuz / belirsiz / kısmi (yalnızca bazı mahalleler) ifadeler ilçeyi tam tatil saymaz
            for x in ilceleri_bul(p, il):
                sayac[x] = sayac.get(x, 0) + 1
    # en az 2 haberde/paragrafta geçen ilçeler (tek kaynaklı yanlışa karşı); sıra korunur
    return [x for x, n in sayac.items() if n >= 2]


def etiket(il, kapsam):
    """Listede görünecek ad: ilin tamamı tatilse sadece il, değilse il (ilçeler)."""
    k = kapsam.get(il) or {"tum": True}
    if k.get("tasimali"):  # okullar açık, sadece taşımalı öğrenciler tatil
        return f"{il} (yalnızca taşımalı eğitim)"
    if k.get("tum"):
        return il
    return f"{il} ({', '.join(k['ilceler'])})" if k.get("ilceler") else f"{il} (bazı ilçeler)"


def ilce_il(metin):
    """Başlıkta il yok ama ilçe varsa (ör. "Kofçaz'da eğitime ara verildi") o ilçenin ili."""
    try:
        ilceler = json.load(open("ilceler.json", encoding="utf-8"))
    except Exception:
        return []
    t = metin.replace("İ", "i").replace("I", "ı").lower()
    sonuc = []
    for il, d in ilceler.items():
        for ilce in d:
            k = ilce.replace("İ", "i").replace("I", "ı").lower()
            if len(k) >= 4 and k != "merkez" and re.search(rf"(?<![a-zçğıöşü]){re.escape(k)}(?=['’ ,.:;\-/]|da\b|de\b|ta\b|te\b|$)", t):
                sonuc.append(il)
    return sorted(set(sonuc)) if len(set(sonuc)) == 1 else []  # belirsizse (aynı ad iki ilde) sayma


def hedef_gun(metin, yayin, saatle=False):
    """Tatilin hangi gün olduğu (date) ya da None."""
    t = metin.replace("I", "ı").replace("İ", "i").lower()
    m = re.search(r"(\d{1,2})\s+(" + "|".join(AYLAR[1:]) + r")", t)
    if m:
        try:
            return datetime.date(yayin.year, AYLAR.index(m.group(2)), int(m.group(1)))
        except ValueError:
            pass
    if "yarın" in t:
        return yayin.date() + datetime.timedelta(days=1)
    if "bugün" in t:
        return yayin.date()
    if saatle:  # tarihsiz başlık: akşam (18+) çıktıysa ertesi gün, sabah (10 öncesi) çıktıysa o gün; arası belirsiz
        if yayin.hour >= 18:
            return yayin.date() + datetime.timedelta(days=1)
        if yayin.hour < 10:
            return yayin.date()
    return None  # tarihsiz başlık hangi güne ait belli değil: kullanılmaz (Konya 2 Aralık haberi 3 Aralık sanılmıştı)


def _etiket(xml, ad):
    m = re.search(rf"<{ad}[^>]*>(.*?)</{ad}>", xml, re.S | re.I)
    if not m:
        return ""
    v = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", m.group(1), flags=re.S)
    return re.sub(r"<[^>]+>", " ", v).replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"').strip()


def duyurular(simdi):
    """{tarih: {il: kaynak}} — son 18 saatteki kesin tatil duyuruları."""
    import email.utils
    sonuc = {}
    for kaynak, url in KAYNAKLAR:
        try:
            xml = http_get(url)
        except Exception as e:
            print(f"{kaynak} alınamadı: {e}")
            continue
        for o in re.findall(r"<item\b[^>]*>(.*?)</item>", xml, re.S | re.I):
            baslik = _etiket(o, "title")
            ozet = _etiket(o, "description")[:300]
            try:
                yayin = email.utils.parsedate_to_datetime(_etiket(o, "pubDate")).astimezone(TR)
            except Exception:
                continue
            if simdi - yayin > datetime.timedelta(hours=18):
                continue
            metin = f"{baslik}. {ozet}"
            if not KESIN.search(baslik) or SORU_OLUMSUZ.search(baslik):
                continue  # başlık kesin değilse (soru, olumsuz, tahmin) sayma
            # il SADECE başlıktan: Google Haberler açıklaması başka haberlerin başlıklarını da içeriyor (yanlış il çıkıyordu)
            baslik_temiz = re.sub(r"\s+-\s+[^-]+$", "", baslik) if kaynak == "Google Haberler" else baslik
            iller = il_bul(baslik_temiz) or ilce_il(baslik_temiz)
            gun = hedef_gun(baslik_temiz if kaynak == "Google Haberler" else metin, yayin, saatle=(kaynak == "Google Haberler"))
            if not iller or gun not in (simdi.date(), simdi.date() + datetime.timedelta(days=1)):
                continue
            if kaynak == "Google Haberler":
                site_ad = baslik.rsplit(" - ", 1)[1] if " - " in baslik else ""
                if not guvenilir_site(site_ad):
                    print("Yerel/bilinmeyen site, sayılmadı:", site_ad, "|", baslik_temiz[:70])
                    continue
            kay = re.sub(r"\s+-\s+[^-]+$", "", baslik) if kaynak == "Google Haberler" else baslik
            link = _etiket(o, "link").strip()
            bolumler = re.split(r",|;|\bama\b|\bfakat\b|\bancak\b|\bise\b|\s[-–]\s", baslik_temiz)
            for il in iller:
                ilk = il.replace("İ", "i").replace("I", "ı").lower()
                bolum = next((b for b in bolumler if ilk in b.replace("İ", "i").replace("I", "ı").lower()), baslik_temiz)
                if BOLUM_OLUMSUZ.search(bolum):
                    print("Olumsuz bölüm, sayılmadı:", il, "|", baslik_temiz)
                    continue
                ilc = ilceleri_bul(baslik_temiz, il)
                if not ilc and re.search(r"(il|kent)\s+merkez|merkezde|merkezindeki", bolum, re.I) and not re.search(r"tüm ilçe", bolum, re.I):
                    ilc = ["Merkez"]  # sadece il merkezi: "il geneli" sayılmaz
                tum = not ilc and not re.search(r"ilçe", baslik_temiz, re.I)  # ilçe adı/ilçe kelimesi yoksa ilin tamamı
                k = sonuc.setdefault(gun.isoformat(), {}).setdefault(il, {"kaynak": f"{kaynak}: {kay[:90]}", "tum": False,
                                                                          "ilceler": []})
                k["tum"] = k["tum"] or tum
                # "il genelinde" açıkça yazıyorsa kesin; yazmıyorsa belirsiz (haberler taşımalı/ilçe tatilini de "X'de okullar tatil" diye verebiliyor)
                acik = bool(re.search(r"il genel|kent genel|tüm il\b|ilin tamamı|il merkezi ve tüm ilçe|tüm ilçelerinde", bolum, re.I))
                k["tum_acik"] = k.get("tum_acik", False) or (acik and not ilc and "taşımalı" not in bolum.lower())
                k["kaynak_say"] = k.get("kaynak_say", 0) + 1
                site = baslik.rsplit(" - ", 1)[1].strip() if kaynak == "Google Haberler" and " - " in baslik else kaynak
                k.setdefault("siteler", [])
                if site not in k["siteler"]:
                    k["siteler"].append(site)
                k["ilceler"] += [x for x in ilc if x not in k["ilceler"]]
                if link and "news.google" not in link and link not in k.setdefault("linkler", []):
                    k["linkler"].append(link)
                # bu haber yalnızca taşımalı eğitimi mi durduruyor? (tüm okullar / yüz yüze eğitim geçmiyorsa)
                bl = bolum.lower()
                if "taşımalı" in bl and not re.search(r"tüm (eğitim|okul)|yüz yüze", bl):
                    k["tasimali_kaynak"] = True
                elif k["tum_acik"] or ilc or re.search(r"tüm (eğitim|okul)", bl):  # sadece açık ifadeler "tam tatil" sayılır
                    k["tam_kaynak"] = True
                sy = re.search(r"(\d+)\s*ilçe", bolum)
                if sy:
                    k["ilce_sayi"] = max(k.get("ilce_sayi", 0), int(sy.group(1)))
                k.setdefault("notlar", [])
                k["notlar"] += [n for n in karar_notlari(f"{bolum} {baslik_temiz}") if n not in k["notlar"]]
    return sonuc


def karar_notlari(metin):
    """Başlıktan kararın türü: taşımalı, yarım gün, süre, uzaktan eğitim, idari izin."""
    m = metin.replace("İ", "i").replace("I", "ı").lower()
    n = []
    if "taşımalı" in m:
        n.append("tasimali")
    if re.search(r"yarım gün|öğleden sonra", m):
        n.append("yarim")
    g = re.search(r"\b(\d|bir|iki|üç)\s*gün", m)
    if g:
        n.append("gun:" + {"bir": "1", "iki": "2", "üç": "3"}.get(g.group(1), g.group(1)))
    if "uzaktan" in m:
        n.append("uzaktan")
    if "idari izin" in m:
        n.append("izin")
    return n


def karar_metni(il, ks, tarih_yazi):
    """Valilik kararının kendi cümlemizle özeti (haber metni kopyalanmaz)."""
    notlar = ks.get("notlar", [])
    ilc = sorted(ks.get("ilceler", []), key=tr_sira)
    if ilc and not ks.get("tum"):
        yer = (", ".join(ilc[:-1]) + " ve " + ilc[-1] if len(ilc) > 1 else ilc[0]) + (" ilçelerinde" if len(ilc) > 1 else " ilçesinde")
    elif ks.get("tum_acik") or (ks.get("elle") and ks.get("tum")):
        yer = "il genelinde"
    elif ks.get("tum"):
        yer = "valilik kararıyla"
    else:
        yer = "bazı ilçelerde"
    gun = next((x[4:] for x in notlar if x.startswith("gun:")), None)
    ne = "yalnızca taşımalı eğitime" if ks.get("tasimali") else "öğleden sonraki derslere" if "yarim" in notlar else "eğitime"
    c = f"{tarih_yazi}: {yer} {gun + ' gün ' if gun and gun != '1' else ''}{ne} ara verildi."
    if "uzaktan" in notlar:
        c += " Dersler uzaktan eğitimle sürecek."
    if "izin" in notlar:
        c += " Kamu personeli için idari izin kararı da açıklandı."
    return c


def sirala(iller):
    return sorted(iller, key=tr_sira)


NUFUS = ("İstanbul Ankara İzmir Bursa Antalya Konya Adana Şanlıurfa Gaziantep Kocaeli Mersin Diyarbakır Hatay Manisa Kayseri "
         "Samsun Balıkesir Tekirdağ Aydın Van Sakarya Denizli Muğla Eskişehir Mardin Trabzon Kahramanmaraş Malatya Erzurum "
         "Sivas Ordu Batman Afyonkarahisar Elazığ Tokat Zonguldak Kütahya Çorum Şırnak Osmaniye Çanakkale Ağrı Giresun Isparta "
         "Aksaray Yozgat Edirne Düzce Muş Kastamonu Uşak Kırklareli Niğde Bitlis Rize Amasya Siirt Nevşehir Bolu Kırşehir "
         "Hakkari Kars Bingöl Burdur Karaman Karabük Kırıkkale Yalova Erzincan Bilecik Sinop Iğdır Bartın Çankırı Artvin "
         "Gümüşhane Kilis Ardahan Tunceli Bayburt").split()


def etiketler(iller):
    """#okullartatil #kartatili + en kalabalık (en çok aranan) en fazla 4 ilin etiketi: #İstanbulokultatil"""
    tam = [x.split(" (")[0] for x in iller if "taşımalı" not in x] or [x.split(" (")[0] for x in iller]
    tam = sorted(set(tam), key=lambda i: NUFUS.index(i) if i in NUFUS else 99)[:4]
    return "#okullartatil #kartatili " + " ".join(f"#{i}okultatil" for i in tam)


def tamlayan(il):
    """Konya'nın, Kırklareli'nin, Sivas'ın, Ordu'nun, Tokat'ın, Muş'un, Gümüşhane'nin"""
    son = next(c for c in reversed(il.lower()) if c in "aeıioöuü")
    u = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}[son]
    return ("'n" if il[-1].lower() in "aeıioöuü" else "'") + u + "n"


def ilk5(etiket_):
    """'Konya (A, B, C, D, E, F, G)' -> 'A, B, C, D, E ve 2 ilçesinde daha' / 'A ve B ilçelerinde'."""
    ilc = etiket_.split(" (")[1].rstrip(")").split(", ")
    if len(ilc) > 5:
        return ", ".join(ilc[:5]) + f" ilçeleri ile {len(ilc) - 5} ilçesinde daha"
    if len(ilc) == 1:
        return f"{ilc[0]} ilçesinde"
    return ", ".join(ilc[:-1]) + f" ve {ilc[-1]} ilçelerinde"


def _ilceler(x):
    """'Konya (A, B)' -> {'A', 'B'}; il geneli / taşımalı / 'bazı ilçeler' için None."""
    if " (" not in x or "taşımalı" in x or "bazı ilçeler" in x:
        return None
    return set(x.split(" (", 1)[1].rstrip(")").split(", "))


def fark(tum, once):
    """Daha önce paylaşılan illeri tekrar yazmamak için: yalnızca yeni il, yeni ilçe ya da il geneli olan kalır."""
    eski = {}
    for x in once:
        eski.setdefault(x.split(" (")[0], x)
    out = []
    for x in tum:
        if x in once:
            continue
        il = x.split(" (")[0]
        e = eski.get(il)
        if e is None:
            out.append(x)
            continue
        yeni_ilc, eski_ilc = _ilceler(x), _ilceler(e)
        if yeni_ilc is None or eski_ilc is None:  # tamamı oldu ya da durumu değişti: il bilgisinin tamamını yaz
            out.append(il if " (" not in x else x)
        else:
            ek = yeni_ilc - eski_ilc
            if ek:
                out.append(f"{il} ({', '.join(sorted(ek, key=tr_sira))})")
    return out


def etiket_gosterim(x, ilce_ac=False):
    """Ana kartta görünen ad: 'Düzce (il geneli)', 'Konya (bazı ilçeler)', 'Sakarya (yalnızca taşımalı eğitim)'.
    İlçe adları yalnızca ilçe_ac (hepsi ana karta sığıyorsa) doğruysa yazılır; yoksa ilçeler sonraki sayfada kalır."""
    il = x.split(" (")[0]
    if "taşımalı" in x:
        return f"{il} (yalnızca taşımalı eğitim)"
    if " (" not in x:
        return f"{il} (il\u00a0geneli)"
    if ilce_ac and "bazı ilçeler" not in x:
        return x
    return f"{il} (bazı ilçeler)"


def _bir(liste):
    return liste[0] if len(liste) == 1 else ", ".join(liste[:-1]) + " ve " + liste[-1]


def anons_metni(iller, tarih_yazi):
    """İlk kartta yazanların aynısı, sesli okunur: il merkezleri (il geneli / bazı ilçeler / taşımalı). İlçe adları okunmaz."""
    tam, kismi, tas = [], [], []
    for x in iller:
        il = x.split(" (")[0]
        (tas if "taşımalı" in x else kismi if " (" in x else tam).append(il)
    parca = [f"{tarih_yazi}, okullar tatil!"]
    if tam:
        parca.append(f"{_bir(tam)} il genelinde tatil.")
    if kismi:
        parca.append(f"{_bir(kismi)} bazı ilçelerinde tatil.")
    if tas:
        parca.append(f"{_bir(tas)} okullar açık, yalnızca taşımalı eğitime ara verildi.")
    return " ".join(parca)


from okul_kart import nehaber_paylas, DRY_RUN  # noqa: E402  (NeHaberÖzet tasarımı + Instagram)


def valilik_kararlari(simdi):
    """ÖNCE valiliklerin kendi duyuruları: 81 valiliğin .gov.tr sitesi + bilinen Instagram hesapları.
    Bulunan resmi karar, haberlerden çıkarılanın yerine geçer. {gun_s: {il: {...}}}"""
    from concurrent.futures import ThreadPoolExecutor
    iller = list(json.load(open("ilceler.json", encoding="utf-8")))

    def bak(il):
        r = None
        try:
            r = valilik_metin.instagramdan(il, simdi)
        except Exception:
            pass
        if not r:
            try:
                r = valilik_metin.siteden_duyuru(il, simdi)
            except Exception:
                r = None
        return il, r

    sonuc = {}
    with ThreadPoolExecutor(16) as ex:
        for il, r in ex.map(bak, iller):
            if not r:
                continue
            m = r["metin"]
            gun = hedef_gun(m, simdi)  # resmi metinde tarih açıkça yazar; yazmıyorsa kullanılmaz
            if gun not in (simdi.date(), simdi.date() + datetime.timedelta(days=1)):
                continue
            ml = m.replace("I", "ı").replace("İ", "i").lower()
            tas = "taşımalı" in ml and not re.search(r"tüm (resmi ve özel )?(eğitim|okul)", ml)
            ilc = [] if re.search(r"il(imiz)? genel|tüm ilçeler", ml) else ilceleri_bul(m, il)
            print(f"Valilik kararı: {il} {gun} {'taşımalı' if tas else ''} {ilc or 'il geneli'} ({r['kaynak']})")
            sonuc.setdefault(gun.isoformat(), {})[il] = {"kaynak": "Valilik", "tum": tas or not ilc, "ilceler": [] if tas else ilc,
                                                         "elle": True, "tasimali": tas, "resmi": r}
    return sonuc


KIS_AYLARI = (11, 12, 1, 2, 3)


def tarama_saati_mi(simdi, durum):
    """Kış aylarında her akşam 18:00-01:00 arası; son taramadan en az 10 dk geçmiş olmalı."""
    if os.getenv("OKUL_ZORLA") == "1":  # elle deneme
        return True
    if simdi.month not in KIS_AYLARI:
        return False
    dk = simdi.hour * 60 + simdi.minute
    if not (dk >= 18 * 60 or dk < 60):
        return False
    try:
        son = datetime.datetime.fromisoformat(durum.get("_son_tarama", ""))
        return (simdi - son).total_seconds() >= 10 * 60
    except ValueError:
        return True


ELLE_URL = "https://raw.githubusercontent.com/serdar5884/bugunhavanasil/main/okul_elle.json"


def elle_kararlar():
    """Elle doğrulanmış kararlar: Bugün hava nasıl projesindeki okul_elle.json (ortak) + varsa buradaki okul_elle.json."""
    sonuc = {}
    try:
        sonuc = json.loads(http_get(ELLE_URL))
    except Exception as e:
        print("Ortak okul_elle.json alınamadı:", e)
    if os.path.exists("okul_elle.json"):
        for g, iller in json.load(open("okul_elle.json", encoding="utf-8")).items():
            sonuc.setdefault(g, {}).update(iller)
    return sonuc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", default="_okul")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.cikti, exist_ok=True)
    simdi = datetime.datetime.now(TR)
    durum = json.load(open(DURUM, encoding="utf-8")) if os.path.exists(DURUM) else {}
    hk = None
    if a.demo:
        bulunan = {(simdi.date() + datetime.timedelta(days=1)).isoformat():
                   {il: "demo" for il in ["Sivas", "Kars", "Ardahan", "Erzurum", "Ağrı", "Bayburt", "Yozgat", "Tokat"]}}
    else:
        # Kendi taramamız ve teyidimiz yok: Bugün hava nasıl botunun teyit ettiği iller (aynı teyit) paylaşılır.
        try:
            hk = hava_okul.kararlar(simdi)
        except Exception as e:
            print("Hava botunun okul durumu okunamadı, paylaşım yok:", e)
            hk = None
        bulunan = {}
        for gun_s, iller in (hk or {}).items():
            for il, k in iller.items():
                bulunan.setdefault(gun_s, {})[il] = dict(k, hava=True)
    yok = set()
    # elle eklenen, doğrulanmış duyurular: okul_elle.json {"2026-12-01": {"Kırklareli": ["Kofçaz", "Vize"], "Kars": []}}
    # (boş liste = ilin tamamı)
    if True:
        for gun_s, iller in elle_kararlar().items():
            if gun_s not in (simdi.date().isoformat(), (simdi.date() + datetime.timedelta(days=1)).isoformat()):
                continue
            for il, ilc in iller.items():
                # elle doğrulanan kapsam haberlerden çıkarılanın yerine geçer ("tasimali" = yalnızca taşımalı eğitim)
                if ilc == "yok":  # doğrulanamayan / yanlış çıkarılan il: o günün listesinden tamamen çıkar
                    bulunan.setdefault(gun_s, {}).pop(il, None)
                    yok.add((gun_s, il))
                    continue
                tas = ilc == "tasimali"
                bulunan.setdefault(gun_s, {})[il] = {"kaynak": "Elle doğrulandı", "tum": tas or not ilc,
                                                     "ilceler": [] if tas else list(ilc), "elle": True, "tasimali": tas}
    paylasim = []
    bekleyen = False
    for gun_s, iller in sorted(bulunan.items()):
        d = durum.setdefault(gun_s, {"iller": {}, "paylasilan": [], "son": ""})
        kapsam = d.setdefault("kapsam", {})
        for (g_, il_) in yok:
            if g_ == gun_s:
                d["iller"].pop(il_, None); kapsam.pop(il_, None)
                d["paylasilan"] = [x for x in d["paylasilan"] if x.split(" (")[0] != il_]
        for il, k in iller.items():
            if isinstance(k, str):  # demo
                k = {"kaynak": k, "tum": True, "ilceler": []}
            d["iller"].setdefault(il, k["kaynak"])
            if k.get("hava") and not k.get("elle"):
                eski_ks = kapsam.get(il, {})
                kapsam[il] = {"tum": k["tum"], "ilceler": list(k["ilceler"]), "tasimali": k["tasimali"],
                              "tum_acik": k["tum_acik"], "hava": True, "teyit": k["teyit"],
                              "notlar": eski_ks.get("notlar", []),
                              "linkler": [k["teyit"]["kaynak"]] if k["teyit"].get("kaynak") else []}
                continue
            if k.get("elle"):
                kapsam[il] = {"tum": k["tum"], "ilceler": list(k["ilceler"]), "elle": True, "tasimali": k.get("tasimali", False),
                              "tum_acik": not k.get("tasimali") and not k["ilceler"],
                              "notlar": kapsam.get(il, {}).get("notlar", []), "linkler": kapsam.get(il, {}).get("linkler", [])}
                if k.get("resmi"):
                    kapsam[il]["tam_metin"] = k["resmi"]
                continue
            ks = kapsam.setdefault(il, {"tum": False, "ilceler": []})
            if ks.get("elle"):
                continue
            ks["ilceler"] += [x for x in k["ilceler"] if x not in ks["ilceler"]]
            ks["tum_acik"] = ks.get("tum_acik", False) or k.get("tum_acik", False)
            ks["ilce_sayi"] = max(ks.get("ilce_sayi", 0), k.get("ilce_sayi", 0))
            ks["siteler"] = list(dict.fromkeys(ks.get("siteler", []) + k.get("siteler", [])))
            ks["kaynak_say"] = ks.get("kaynak_say", 0) + k.get("kaynak_say", 1)
            ks["tasimali_kaynak"] = ks.get("tasimali_kaynak", False) or k.get("tasimali_kaynak", False)
            # ilçe adı veren haber varsa, ayrıca "il genelinde" denmedikçe ilin tamamı sayılmaz
            # "14 ilçede tatil" gibi sayı veren haber varsa il geneli değildir
            ks["tum"] = ks["tum_acik"] or (not ks["ilceler"] and not ks["ilce_sayi"] and (ks["tum"] or k["tum"]))
            ks["notlar"] = list(dict.fromkeys(ks.get("notlar", []) + k.get("notlar", [])))
            ks["linkler"] = list(dict.fromkeys(ks.get("linkler", []) + k.get("linkler", [])))[:8]
            ks["tam_kaynak"] = ks.get("tam_kaynak") or k.get("tam_kaynak", False)
            ks["tasimali"] = not ks["tam_kaynak"] and ks["tasimali_kaynak"]
            if not ks["tum"] and not ks.get("elle") and len(ks["ilceler"]) < max(ks.get("ilce_sayi", 0), 1) and not a.demo:
                ek = ilceler_haberden(il, datetime.date.fromisoformat(gun_s), simdi)
                ks["ilceler"] += [x for x in ek if x not in ks["ilceler"]]
            # kapsamı belirsiz il (sadece "X'de eğitime ara verildi" gibi başlıklar): netleşene kadar paylaşılmaz
            ks["kesin"] = bool(ks["tum_acik"] or ks["ilceler"] or ks["tasimali"] or ks["tam_kaynak"] or ks["ilce_sayi"] or ks["kaynak_say"] >= 3)
        def guvenilir(il):
            ks = kapsam.get(il, {})
            if ks.get("elle") or ks.get("hava"):
                return True
            return ks.get("kesin", True) and (len(ks.get("siteler", [])) >= 2 or ks.get("tam_metin"))
        if not a.demo:  # yalnızca hava botunun şu an teyitli tuttuğu iller
            for il in [x for x in d["iller"] if x not in iller and not kapsam.get(x, {}).get("elle")]:
                d["iller"].pop(il, None); kapsam.pop(il, None)
        kesinler = [il for il in d["iller"] if guvenilir(il)]
        for il in set(d["iller"]) - set(kesinler):
            print("Kapsam belirsiz, bekleniyor:", il)
        # Claude teyidi: paylaşılmamış her il, paylaşımdan önce internette araştırılıp doğrulanır (elle doğrulananlar hariç)
        gun_ = datetime.date.fromisoformat(gun_s)
        paylasilmis = {x.split(" (")[0] for x in d["paylasilan"]}
        if not a.demo and not (gun_ < simdi.date() or (gun_ == simdi.date() and simdi.hour >= 10)):
            gun_yazi = f"{gun_.day} {AYLAR[gun_.month].capitalize()} {gun_.year} {GUNLER[gun_.weekday()]}"
            bugun_yazi = f"{simdi.day} {AYLAR[simdi.month].capitalize()} {simdi.year} saat {simdi:%H:%M}"
            for il in list(kesinler):
                ks = kapsam.setdefault(il, {"tum": True, "ilceler": []})
                t = ks.get("teyit")
                if ks.get("elle") or (il in paylasilmis and not t):  # teyitten önce paylaşılmış eski kayıtlar
                    continue
                if not ks.get("hava") or not t:  # hava botunun teyit etmediği il paylaşılmaz
                    print(f"{il}: hava botunda teyit yok, paylaşılmaz")
                    kesinler.remove(il)
                    continue
                if not t["dogru"]:
                    kesinler.remove(il)
                    continue
                # Claude'un bulduğu kapsam (il geneli / ilçeler / taşımalı) esas alınır
                ks["tasimali"] = t["kapsam"] == "tasimali"
                ks["tum"] = t["kapsam"] in ("il_geneli", "tasimali")
                ks["tum_acik"] = t["kapsam"] == "il_geneli"
                if t["kapsam"] == "ilceler":
                    ks["ilceler"] = t["ilceler"]
                if t.get("kaynak"):
                    ks["linkler"] = [t["kaynak"]] + [x for x in ks.get("linkler", []) if x != t["kaynak"]]
        tum = sirala([etiket(il, kapsam) for il in kesinler])
        once = set(d["paylasilan"])
        yeni_liste = fark(tum, list(once))  # daha önce paylaşılanlar tekrar yazılmaz
        yeni = [x.split(" (")[0] for x in yeni_liste]
        if not yeni:
            continue
        gecen = (simdi - datetime.datetime.fromisoformat(d["son"])).total_seconds() / 3600 if d["son"] else 99
        sayi = d.get("sayi", 0)
        elle_var = any(kapsam.get(il, {}).get("elle") for il in kesinler)  # elle düzeltme: bekleme yok
        if not elle_var and (sayi >= 3 or (sayi and len(yeni) < 3 and gecen < 1)):
            print(f"{gun_s}: {len(yeni)} yeni il, güncelleme bekliyor")
            bekleyen = True
            continue
        gun = datetime.date.fromisoformat(gun_s)
        # tatil haberi: bir önceki gün (akşam) ya da en geç tatil gününün sabahı (10:00'a kadar) paylaşılır
        if gun < simdi.date() or (gun == simdi.date() and simdi.hour >= 10):
            print(f"{gun_s}: tatil günü sabahı geçti, paylaşılmaz")
            continue
        if not nehaber_paylas(gun, yeni_liste, simdi, a.cikti, guncelleme=bool(sayi)):
            bekleyen = True
            continue  # paylaşılamadı: durum değişmez, sonraki çalışmada yeniden denenir
        paylasim.append({"gun": gun_s, "iller": yeni_liste})
        d["paylasilan"] = tum
        d["son"] = simdi.isoformat()
        d["sayi"] = sayi + 1
        print(f"{gun_s}: {len(tum)} il ({len(yeni)} yeni) -> paylaşıldı")
    if not a.demo and hk is not None:  # iş akışı kapısı (hava_okul.py): aynı kararlarla boşuna çalışılmaz
        durum["_hava_imza"] = hava_okul.imza(hk)
        durum["_bekleyen"] = bekleyen
    # 3 günden eski kayıtları sil
    for k in [k for k in durum if not k.startswith("_") and k < (simdi.date() - datetime.timedelta(days=3)).isoformat()]:
        del durum[k]
    if not a.demo and not DRY_RUN:
        json.dump(durum, open(DURUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(paylasim), "okul tatili paylaşımı yapıldı" + (" (deneme, paylaşılmadı)" if DRY_RUN else ""))


if __name__ == "__main__":
    main()
