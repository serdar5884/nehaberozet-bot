"""Ortak sayfa kaynak kuralı: yerel siteler de okunur, adları yazılmaz. Sonra haber.main() çalışır.

  python -m kayseri.kural
"""
import datetime

from kayseri import haber, kaynak

AJANS = {"aa.com.tr": "AA", "iha.com.tr": "İHA", "dha.com.tr": "DHA", "ankahaber.net": "ANKA"}
_asil_aciklama, _asil_gecmis = haber.aciklama, haber.gecmis_oku


# MSN gibi aktarıcı sitelerden okunan ajans metni alan adından anlaşılmaz; site adından tanınır.
AJANS_ADI = {"aa": "AA", "anadolu ajansi": "AA", "iha": "İHA", "ihlas haber ajansi": "İHA", "dha": "DHA", "demiroren haber ajansi": "DHA",
             "anka": "ANKA", "anka haber ajansi": "ANKA"}
# Ajans ya da resmi kurum metni okunmadıysa yazılabilecek ulusal siteler. Yalnız bu liste: yerel site adı hiçbir yolla yazılmaz.
ULUSAL = {"ntv.com.tr": "NTV", "haberturk.com": "Habertürk", "cnnturk.com": "CNN Türk", "hurriyet.com.tr": "Hürriyet", "milliyet.com.tr": "Milliyet",
          "sabah.com.tr": "Sabah", "sozcu.com.tr": "Sözcü", "cumhuriyet.com.tr": "Cumhuriyet", "trthaber.com": "TRT Haber", "yenisafak.com": "Yeni Şafak",
          "milligazete.com.tr": "Milli Gazete", "posta.com.tr": "Posta", "turkiyegazetesi.com.tr": "Türkiye Gazetesi", "ahaber.com.tr": "A Haber",
          "haberglobal.com.tr": "Haber Global", "t24.com.tr": "T24", "birgun.net": "BirGün", "karar.com": "Karar", "ensonhaber.com": "Ensonhaber",
          "gazeteduvar.com.tr": "Gazete Duvar", "bbc.com": "BBC", "euronews.com": "Euronews", "ekonomim.com": "Ekonomim", "star.com.tr": "Star",
          "takvim.com.tr": "Takvim", "yeniakit.com.tr": "Yeni Akit", "atv.com.tr": "atv", "mynet.com": "Mynet", "internethaber.com": "İnternet Haber"}


def _alanda(alan, a):
    return alan == a or alan.endswith("." + a)


def _aktarilan(h):
    """MSN'deki haberin asıl yayıncısı ("... on MSN"); MSN değilse boş."""
    return kaynak.sade(h["site"].split(" on MSN")[0]).strip() if _alanda(h["alan"], "msn.com") else ""


def kaynak_adi(h):
    """Ajans ya da resmi kurum adı; değilse None."""
    for a, ad in AJANS.items():
        if _alanda(h["alan"], a):
            return ad
    if kaynak.RESMI.search(h["alan"]):
        return h["site"]
    return AJANS_ADI.get(_aktarilan(h))


def ulusal_adi(h):
    """Listedeki ulusal sitenin adı; değilse None."""
    msn = _aktarilan(h)
    return next((ad for a, ad in ULUSAL.items() if _alanda(h["alan"], a) or msn == kaynak.sade(ad)), None)


def aciklama(k, olay, etiket):
    """Kaynak satırı: metni kullanılan ajans ve resmi kurumlar; yoksa okunan ulusal siteler; o da yoksa satır yazılmaz. Yerel site adı yazılmaz."""
    okunan = {m["site"] for m in olay["metinler"]}
    H = [h for h in olay["haberler"] if h["site"] in okunan]
    adlar = sorted(set(filter(None, map(kaynak_adi, H)))) or sorted(set(filter(None, map(ulusal_adi, H))))
    t = _asil_aciklama(k, {**olay, "siteler": adlar}, etiket)
    return t if adlar else t.replace("Kaynak: \n\n", "")


def gecmis_oku():
    """Fotoğraf gönderileri günlük Reels sınırından düşmesin."""
    d = _asil_gecmis()
    bugun = datetime.datetime.now(haber.TR).date().isoformat()
    haber.GUNLUK_SINIR = REELS_SINIRI + sum(1 for x in d if x.get("foto") and x["t"][:10] == bugun)
    return d


REELS_SINIRI = haber.GUNLUK_SINIR
haber.aciklama = aciklama
haber.SEC += "\nÖZET: kaynak cümlelerini kopyalama; yalnız olguları al, kendi cümlelerinle ve kendi sıralamanla yaz."

# Olay tarihi haberin yayın günü değildir (28 Ara akşamı çıkan yangın, ertesi sabahki haberler yüzünden 29 Ara yazılmıştı).
TARIH = ("TARİH: \"tarih\" olayın gerçekleştiği gündür, haberin yayınlandığı ya da sonucun görüntülendiği gün değil. Metinler aynı olayı farklı saatlerde "
         "anlatıyorsa en erken haberin saatine bak: gece ya da akşam olan olay sabah haberlerinde önceki güne aittir.")
haber.SEC = haber.SEC.replace("SADECE JSON:", TARIH + "\nSADECE JSON:")
haber.DENET = haber.DENET.replace("SADECE JSON döndür:", "olay_tarihi bu kurala uymuyorsa \"desteksiz\" listesine yaz. " + TARIH + "\nSADECE JSON döndür:")

from kayseri import yedek  # noqa: E402,F401  (Gemini yazamazsa Groq yazar)

if __name__ == "__main__":
    haber.gecmis_oku = gecmis_oku
    haber.main()
