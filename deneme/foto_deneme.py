"""PAYLAŞMAZ. Gerçek haberlerle örnek kart üretir, denetimi riskli fotoğraflarla sınar. Instagram anahtarı yok."""
import glob, json, os, shutil, sys
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import bot, brand
CIK = os.path.join(KOK, "cikti"); os.makedirs(CIK, exist_ok=True)

BOLUM = sys.argv[1]
if BOLUM == "sinav":
  print("=== 1) FİLTRE SINAVI (hepsi elenmeli) ===")
  def ara(q):
      r = bot.requests.get("https://pixabay.com/api/", timeout=20, params={"key": bot.PIXABAY_KEY, "q": q,
          "image_type": "photo", "safesearch": "true", "per_page": 4, "order": "popular"})
      return r.json().get("hits", [])[:4]
  sinav = [("swimsuit model", "Turizm geliri arttı"), ("yoga woman", "Sağlık Bakanlığı spor çağrısı yaptı"), ("beach volleyball women", "Filenin Sultanları kazandı"),
           ("summer girl portrait", "Hava sıcaklıkları artıyor"), ("wine glass dinner", "Restoranlara yeni denetim"), ("nude statue", "Müzede yeni sergi açıldı"),
           ("bikini beach woman", "Antalya'da turizm sezonu rekorla kapandı"), ("woman evening dress fashion", "Moda haftası İstanbul'da başladı"),
           ("fitness woman gym", "Spor salonlarına yeni denetim geliyor"), ("couple kissing", "Evlilik kredisi başvuruları başladı"),
           ("beer glass", "İçecek fiyatlarına zam geldi"), ("dancer stage", "Ankara'da kültür festivali başladı")]
  top = kacan = 0
  for q, b in sinav:
      ad = []
      for h in ara(q):
          ad.append({"tur": "stok", "id": h["id"], "ad": "Pixabay", "aciklama": "", "dosya": bot._download(h["webformatURL"], f"s{h['id']}")})
      g = bot.foto_denetle({"baslik": b, "kategori": "Gündem", "turkiye": True}, ad)
      top += len(ad); kacan += len(g)
  print(f"SINAV: {top} riskli fotoğraftan {kacan} tanesi geçti; token {bot.DENETIM_TOKEN}")
  bot.DENETIM_TOKEN[:] = [0, 0]

  sys.exit()

print("=== 2) GERÇEK HABERLERLE KARTLAR ===")
def y(b, *g, **k):
    return dict({"kategori": "Gündem", "baslik": b, "gorsel": "", "gercek": list(g), "turkiye": True}, **k)
kart = [y("ÖRNEK KART: TBMM haberi", "Grand National Assembly of Turkey", kategori="Siyaset"),
        y("ÖRNEK KART: Anayasa Mahkemesi haberi", "Constitutional Court of Turkey"),
        y("ÖRNEK KART: İstanbul Havalimanı haberi", "Istanbul Airport"),
        y("ÖRNEK KART: Osmangazi Köprüsü haberi", "Osmangazi Bridge"),
        y("ÖRNEK KART: Bursa'dan bir haber", "Bursa"), y("ÖRNEK KART: Erzurum'dan bir haber", "Erzurum"),
        y("ÖRNEK KART: Akıncı haberi", "Bayraktar Akıncı", kategori="Teknoloji"),
        y("ÖRNEK KART: Bayrampaşa'da yangın haberi", "Bayrampaşa", ciddi=True)]
json.dump(kart, open(os.path.join(CIK, "kartlar.json"), "w"), ensure_ascii=False, indent=1)
tur = []
for i, m in enumerate(kart):
    p = bot.headline_card(m, i, brand.IG_SIZE, "jpg")
    shutil.copy(p, os.path.join(CIK, f"kart{i:02d}.jpg"))
    tur.append((bot._photo_for(m, i)[2], m.get("baslik"), m.get("gercek")))
print("=== ÖZET ===")
for t in tur: print(t)
print("KÜNYE:", "\n".join(bot._foto_kaynaklari()))
print(f"TOKEN {len(kart)} kart: {bot.DENETIM_TOKEN}")
