"""Ortak sayfa kaynak kuralı: yerel siteler de okunur, adları yazılmaz. Sonra haber.main() çalışır.

  python -m kayseri.kural
"""
import datetime

from kayseri import haber, kaynak

AJANS = {"aa.com.tr": "AA", "iha.com.tr": "İHA", "dha.com.tr": "DHA", "ankahaber.net": "ANKA"}
_asil_aciklama, _asil_gecmis = haber.aciklama, haber.gecmis_oku


def kaynak_adi(h):
    alan = h["alan"]
    for a, ad in AJANS.items():
        if alan == a or alan.endswith("." + a):
            return ad
    return h["site"] if kaynak.RESMI.search(alan) else None


def aciklama(k, olay, etiket):
    """Kaynak satırında yalnız metni kullanılan ajans ve resmi kurumlar yazar; hiçbiri yoksa satır yazılmaz."""
    okunan = {m["site"] for m in olay["metinler"]}
    adlar = sorted({kaynak_adi(h) for h in olay["haberler"] if h["site"] in okunan and kaynak_adi(h)})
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

if __name__ == "__main__":
    haber.gecmis_oku = gecmis_oku
    haber.main()
