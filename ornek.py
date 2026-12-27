"""Elle seçilmiş gerçek haberlerle örnek (paylaşmaz). Fotoğraf arama, denetim, ses ve video botun kendi yolundan geçer."""
import bot, insta
from flas import kart
def k(kat, b, v, g, ana, yedek, gercek=(), **e):
    return dict(dict(kategori=kat, baslik=b, vurgu=v, gorsel=g, gorsel_ana=ana, gorsel_yedek=yedek, yer="", yer_yeterli=False, gercek=list(gercek),
                     takim="", etki="", turkiye=True, ciddi=False, kisi="", saat="27.12 00:30", sondakika=False), **e)
res = {"kanca": "Sarıyer'de zincirleme kaza", "soru": "", "arama": ["Sarıyer kaza", "sarı kod uyarısı", "Galatasaray Fenerbahçe kupa finali"],
 "etiketler": ["#SonDakika", "#Sarıyer"],
 "maddeler": [
  "İstanbul Sarıyer'de üç otomobilin karıştığı kazada 9 kişi yaralandı; araçlarda sıkışanları itfaiye kurtardı.",
  "Meteoroloji; Antalya, Muğla, Mersin, Burdur ve Isparta'nın bazı ilçeleri için bugün sarı kodlu kuvvetli yağış uyarısı yaptı.",
  "Pendik'te 5 katlı binanın giriş katındaki iş yerinde patlama oldu; 1'i ağır 4 kişi yaralandı, 12 daire tahliye edildi.",
  "Afyonkarahisar'da Sultan Dağları'nda yoğun kar nedeniyle mahsur kalan 4 dağcıyı jandarma ve AFAD ekipleri kurtardı.",
  "Basketbolda Kadınlar Türkiye Kupası finalinde Galatasaray ile Fenerbahçe bugün saat 18.00'de Kocaeli'de karşılaşacak.",
  "Beyrut'ta Hizbullah destekçilerinin protestosu nedeniyle havalimanındaki öğleden önceki uçuşlar askıya alındı."],
 "kartlar": [
  k("Gündem", "Sarıyer'de zincirleme kaza: 9 yaralı", "9 yaralı", "car accident damaged car", "car", "broken windshield car", ["Sarıyer"], ciddi=True, saat="27.12 07:03", sondakika=True),
  k("Gündem", "Beş ile sarı kodlu kuvvetli yağış uyarısı", "kuvvetli yağış uyarısı", "heavy rain storm street", "rain", "storm clouds rain", ["Antalya"]),
  k("Gündem", "Pendik'te iş yerinde patlama: 1'i ağır 4 yaralı", "4 yaralı", "broken window glass shards", "glass", "rubble debris bricks", ["Pendik"], ciddi=True),
  k("Gündem", "Karda mahsur kalan 4 dağcı kurtarıldı", "4 dağcı kurtarıldı", "snow mountain climbers", "snow", "snowy mountain winter", ["Sultan Dağları", "Afyonkarahisar"]),
  k("Spor", "Kadın basketbolunda kupa finali bugün: Galatasaray Fenerbahçe", "Galatasaray Fenerbahçe", "basketball hoop court", "basketball", "basketball ball", []),
  k("Dünya", "Beyrut'ta protesto nedeniyle uçuşlar askıya alındı", "uçuşlar askıya alındı", "airplane airport runway", "airplane", "airport terminal", ["Beirut–Rafic Hariri International Airport"], turkiye=False)]}
insta.KAYNAK[:] = ["AA", "DHA", "Meteoroloji Genel Müdürlüğü"]
bot.metin_bagla(res)
ig = bot.instagram_flash(res, res["etiketler"])
print(ig[1])
bot.instagram_post(ig)
kart.acilis("FLAŞ HABER!", "5 ile sarı kod", bot.NOW.date(), 6).save("_flas_acilis_flas.jpg", quality=93)
kart.acilis("SON DAKİKA!", res["kanca"], bot.NOW.date(), 6).save("_flas_acilis_son.jpg", quality=93)
