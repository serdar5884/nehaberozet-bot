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

print("=== 2)")
bot._WIKI_BEKLE[0] = 150
if BOLUM == "model":
  pass
print("=== KÜNYE HAM ===")
r = bot._wget("https://commons.wikimedia.org/w/api.php", params={"action": "query", "pageids": "2647973", "prop": "imageinfo", "iiprop": "extmetadata", "format": "json"})
em = r.json()["query"]["pages"]["2647973"]["imageinfo"][0]["extmetadata"]
print("HAM", {k: em.get(k, {}).get("value") for k in ("Artist", "Credit", "Attribution")})
print("KART", bot._kaynak(em, "CC BY-SA 3.0", 2647973))
print("=== MODEL SINAVI ===")
S = [("Milli hızlı tren tüm testlerden geçti", "Yüksek Hızlı Tren", False), ("Yeni hızlı tren setleri testleri tamamladı", "Yüksek Hızlı Tren", False), ("Ankara-Sivas YHT seferlerine ek vagon", "Yüksek Hızlı Tren", True),
     ("KAAN savaş uçağı yeni test uçuşunu yaptı", "TAI TF Kaan", True), ("KAAN savaş uçağı yeni test uçuşunu yaptı", "TAI T129 ATAK", False),
     ("TCG Anadolu Akdeniz'de göreve çıktı", "TCG Anadolu", True), ("TCG Anadolu Akdeniz'de göreve çıktı", "TCG Barbaros", False),
     ("Togg T10X'e yeni sürüm geldi", "Togg T10X", True), ("Togg T10X'e yeni sürüm geldi", "Tofaş Şahin", False),
     ("Osmangazi Köprüsü'nde bakım çalışması başladı", "Osmangazi Bridge", True), ("Osmangazi Köprüsü'nde bakım çalışması başladı", "Yavuz Sultan Selim Bridge", False)]
for i, (b, g, dogru) in enumerate(S if BOLUM == "model" else []):
    m = {"kategori": "Gündem", "baslik": b, "turkiye": True, "gercek": [g]}
    ad = bot.gercek_adaylari(m, 200 + i)
    gec = bot.foto_denetle(m, ad)
    print(f"MODEL {'DOĞRU' if dogru else 'YANLIŞ'} '{g}' -> {b}: {len(ad)} aday, {len(gec)} geçti")
if BOLUM == "model": sys.exit()
print("=== GERÇEK HABER ===")
news = bot.collect(24)
sec = [x for i in bot._compact(news, per_cat=40).values() for x in i if "tren" in x["baslik"].lower() or "ŞAHİN" in x["baslik"]][:3]
kart = bot.turkey_first(bot.summarize_flash(sec), "maddeler", "kartlar").get("kartlar", [])[:3]
kart.append({"kategori": "Siyaset", "baslik": "ÖRNEK KART: TBMM haberi", "turkiye": True, "gorsel": "", "gercek": ["Grand National Assembly of Turkey"]})
bot._WIKI_BEKLE[0] = 120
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
