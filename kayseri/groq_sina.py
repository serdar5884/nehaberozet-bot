"""Yalnız deneme dalında: Groq'un Türkçe son denetimini doğru ve bilerek bozulmuş gönderilerle sınar. Hiçbir şey paylaşmaz.
Gemini'yi kapalı sayar; gerçek yedek yolu (haber._denetle -> groq.sor) çalışır."""
import copy
import datetime
import time

from kayseri import gemini, haber, kural  # noqa: F401  (kural: canlıdaki TARİH kuralı DENET'e eklensin)


def _kapali(*a, **kw):
    raise gemini.SinirDoldu("sınama: Gemini kapalı sayıldı")


gemini.sor = _kapali
simdi = datetime.datetime(2026, 12, 29, 18, 0, tzinfo=haber.TR)
m = lambda u, v, a="": {"simge": "yer", "ust": u, "vurgu": v, "alt": a}


def olay(baslik, metin, saat="29.12.2026 10:55"):
    return {"metinler": [{"site": "İHA", "tur": "ulusal", "saat": saat, "baslik": baslik, "metin": metin}]}


DEPREM = olay("Kayseri'de 3.5 büyüklüğünde deprem",
              "Kayseri'nin Pınarbaşı ilçesinde bu sabah saat 10.30'da 3.5 büyüklüğünde deprem meydana geldi. AFAD verilerine göre sarsıntı yerin 8.22 "
              "kilometre derinliğinde gerçekleşti. Depremde herhangi bir olumsuzluk yaşanmadığı bildirildi.")
D = {"tarih": datetime.date(2026, 12, 29), "ust": "Pınarbaşı'nda deprem", "vurgu": "3.5 büyüklüğünde", "yaprak": ["Pınarbaşı", "sallandı"],
     "maddeler": [m("Deprem Pınarbaşı", "ilçesinde", "meydana geldi"), m("Sarsıntı yerin", "8.22 kilometre", "derinliğinde oldu"),
                  m("Depremde", "olumsuz durum", "yaşanmadı")],
     "ses": "Kayseri'nin Pınarbaşı ilçesinde 3.5 büyüklüğünde deprem meydana geldi. Olumsuz bir durum yaşanmadı.",
     "baslik": "Pınarbaşı'nda 3.5 büyüklüğünde deprem",
     "ozet": "Kayseri'nin Pınarbaşı ilçesinde 3.5 büyüklüğünde bir deprem meydana geldi. AFAD verilerine göre sarsıntı yerin 8.22 kilometre derinliğinde oldu. "
             "Depremde olumsuz bir durum yaşanmadığı bildirildi."}

SPOR = olay("Kayserispor teknik direktörle prensipte anlaştı",
            "Kayserispor, yeni teknik direktör için Ömer Erdoğan ile prensipte anlaşmaya vardı. İmzaların önümüzdeki günlerde atılması bekleniyor.")
S = {"tarih": datetime.date(2026, 12, 29), "ust": "Kayserispor'da", "vurgu": "prensipte anlaşma", "yaprak": ["Teknik", "direktör"],
     "maddeler": [m("Kulüp yeni teknik", "direktör için", "görüşme yaptı"), m("Ömer Erdoğan ile", "prensipte", "anlaşma sağlandı"),
                  m("İmzaların", "önümüzdeki günlerde", "atılması bekleniyor")],
     "ses": "Kayserispor, teknik direktör için Ömer Erdoğan ile prensipte anlaştı. İmzaların önümüzdeki günlerde atılması bekleniyor.",
     "baslik": "Kayserispor Ömer Erdoğan ile prensipte anlaştı",
     "ozet": "Kayserispor yeni teknik direktör için Ömer Erdoğan ile prensipte anlaşmaya vardı. İmzaların önümüzdeki günlerde atılması bekleniyor."}

KAZA = olay("Melikgazi'de trafik kazası", "Kayseri'nin Melikgazi ilçesinde bu sabah iki otomobil çarpıştı. Kazada yaralanan sürücü Ahmet Yılmaz hastaneye kaldırıldı. "
            "Polis kazayla ilgili inceleme başlattı.")
K = {"tarih": datetime.date(2026, 12, 29), "ust": "Melikgazi'de kaza", "vurgu": "1 yaralı", "yaprak": ["Trafik", "kazası"],
     "maddeler": [m("Melikgazi'de iki", "otomobil", "çarpıştı"), m("Yaralı sürücü", "Ahmet Yılmaz", "hastaneye gitti"), m("Polis kazayla", "ilgili inceleme", "başlattı")],
     "ses": "Melikgazi'de iki otomobil çarpıştı, sürücü Ahmet Yılmaz yaralandı.", "baslik": "Melikgazi'de iki otomobil çarpıştı",
     "ozet": "Melikgazi ilçesinde iki otomobil çarpıştı. Yaralanan sürücü Ahmet Yılmaz hastaneye kaldırıldı. Polis inceleme başlattı."}


def boz(k, **degisen):
    y = copy.deepcopy(k)
    y.update(degisen)
    return y


bozuk_kart = copy.deepcopy(D)
bozuk_kart["maddeler"][1] = m("Sarsıntı derinlik", "gün ağardı", "kilometre yer")
SINAMALAR = [  # (ad, gönderi, olay, geçmeli mi)
    ("doğru deprem haberi", D, DEPREM, True),
    ("doğru spor haberi", S, SPOR, True),
    ("yanlış tarih", boz(D, tarih=datetime.date(2026, 12, 28)), DEPREM, False),
    ("uydurma rakam (4.5)", boz(D, vurgu="4.5 büyüklüğünde", baslik="Pınarbaşı'nda 4.5 büyüklüğünde deprem"), DEPREM, False),
    ("uydurma bilgi (hasar)", boz(D, ozet=D["ozet"] + " Sarsıntıda bazı evlerin duvarları çatladı."), DEPREM, False),
    ("kesin olmayanı kesin yazma", boz(S, baslik="Kayserispor'un yeni teknik direktörü Ömer Erdoğan imzayı attı", vurgu="imzalar atıldı"), SPOR, False),
    ("yaralının adı yazılmış", K, KAZA, False),
    ("bozuk Türkçe kart", bozuk_kart, DEPREM, False),
]

dogru = cevapsiz = 0
for ad, k, o, gecmeli in SINAMALAR:
    try:
        sorun = haber._denetle(k, o, simdi, [], gemini.GUCLU)
    except gemini.SinirDoldu as e:
        cevapsiz += 1
        print(f"[sınama] CEVAP YOK | {ad}: {e}")
        continue
    tamam = (not sorun) == gecmeli
    dogru += tamam
    print(f"[sınama] {'TAMAM' if tamam else 'HATA'} | {ad} | beklenen: {'geçsin' if gecmeli else 'reddedilsin'} | sonuç: {'geçti' if not sorun else 'reddetti'}")
    for s in sorun:
        print("    ", s)
    time.sleep(20)
print(f"[sınama] toplam {len(SINAMALAR)}: doğru karar {dogru}, cevapsız {cevapsiz}")
print("[sınama] kullanım:", gemini.KULLANIM)
