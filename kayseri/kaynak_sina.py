"""Yalnız deneme dalında: bugünkü gerçek haberlerde kaynak satırının eski ve yeni hâlini yazar. Yapay zekâ ve Instagram kullanmaz, hiçbir şey paylaşmaz."""
import datetime

from kayseri import haber, kaynak, kural

simdi = datetime.datetime.now(haber.TR)
O = kaynak.guncel_olaylar(18, simdi)
O = [o for o in (kaynak.metin_ekle(o) for o in O[:16]) if o["metinler"]]
sayac, ornek = {"ajans/resmi": 0, "ulusal site": 0, "satır yok": 0}, {}
for o in O:
    okunan = {m["site"] for m in o["metinler"]}
    H = [h for h in o["haberler"] if h["site"] in okunan]
    eski = sorted({h["site"] if kaynak.RESMI.search(h["alan"]) else ad for h in H for a, ad in [*kural.AJANS.items(), ("", None)]
                   if (a and (h["alan"] == a or h["alan"].endswith("." + a))) or (not a and kaynak.RESMI.search(h["alan"]))})
    ajans = sorted(set(filter(None, map(kural.kaynak_adi, H))))
    yeni = ajans or sorted(set(filter(None, map(kural.ulusal_adi, H))))
    tur = "ajans/resmi" if ajans else "ulusal site" if yeni else "satır yok"
    sayac[tur] += 1
    baslik = o["haberler"][-1]["baslik"]
    print(f"[sınama] {baslik}\n     okunan: {sorted((h['site'], h['alan'], h['tur']) for h in H)}\n     eski: {eski or '-'} | yeni: {yeni or '-'}")
    ornek.setdefault(tur, (baslik, o))
print("[sınama] olay sayısı", len(O), sayac)
for tur, (baslik, o) in ornek.items():
    k = {"tarih": o["ilk"].date(), "baslik": baslik, "ozet": "[haber özeti: 3-5 cümle]"}
    print(f"---- örnek ({tur}) ----\n" + haber.aciklama(k, o, "KAYSERİ GÜNDEMİ") + "\n---- örnek sonu ----")
