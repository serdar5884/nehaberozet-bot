"""Okul tatili modülü için yardımcılar (bugunhavanasil projesinden: il listesi, http, Türkçe sıralama)."""
import time
import urllib.request

PLAKA = ["", "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara", "Antalya", "Artvin",
         "Aydın", "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale",
         "Çankırı", "Çorum", "Denizli", "Diyarbakır", "Edirne", "Elazığ", "Erzincan", "Erzurum",
         "Eskişehir", "Gaziantep", "Giresun", "Gümüşhane", "Hakkari", "Hatay", "Isparta", "Mersin",
         "İstanbul", "İzmir", "Kars", "Kastamonu", "Kayseri", "Kırklareli", "Kırşehir", "Kocaeli",
         "Konya", "Kütahya", "Malatya", "Manisa", "Kahramanmaraş", "Mardin", "Muğla", "Muş", "Nevşehir",
         "Niğde", "Ordu", "Rize", "Sakarya", "Samsun", "Siirt", "Sinop", "Sivas", "Tekirdağ", "Tokat",
         "Trabzon", "Tunceli", "Şanlıurfa", "Uşak", "Van", "Yozgat", "Zonguldak", "Aksaray", "Bayburt",
         "Karaman", "Kırıkkale", "Batman", "Şırnak", "Bartın", "Ardahan", "Iğdır", "Yalova", "Karabük",
         "Kilis", "Osmaniye", "Düzce"]


def http_get(url, headers=None, deneme=3):
    for i in range(deneme):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:
            if i == deneme - 1:
                raise RuntimeError(f"{url} -> {e}")
            time.sleep(2)


ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_sira(ad):
    """Türkçe alfabetik sıralama anahtarı."""
    k = ad.replace("İ", "i").replace("I", "ı").lower()
    return [ALFABE.index(c) if c in ALFABE else 99 for c in k]
