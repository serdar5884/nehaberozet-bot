"""Okul tatili kararları Bugün hava nasıl botundan gelir (aynı teyit, ikinci kez ücretli teyit yok).

Hava botu her il için Claude teyidini yapar ve sonucu kendi deposundaki okul_durum.json'a yazar.
NeHaberÖzet yalnızca orada teyidi DOĞRU olan (ya da elle doğrulanmış) illeri paylaşır.
Dosya okunamazsa hiçbir il paylaşılmaz (güvenli taraf). Ek kütüphane gerektirmez.
"""
import datetime, hashlib, json, os, urllib.request

API = "https://api.github.com/repos/serdar5884/bugunhavanasil/contents/okul_durum.json?ref=main"
TR = datetime.timezone(datetime.timedelta(hours=3))


def hava_durumu():
    h = {"Accept": "application/vnd.github.raw+json", "User-Agent": "nehaberozet-bot"}
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if tok:
        h["Authorization"] = "Bearer " + tok
    with urllib.request.urlopen(urllib.request.Request(API, headers=h), timeout=30) as r:
        return json.load(r)


def kararlar(simdi=None, durum=None):
    """{gun: {il: {"tum", "ilceler", "tasimali", "tum_acik", "elle", "teyit", "kaynak"}}} — yalnızca paylaşılabilir günler."""
    simdi = simdi or datetime.datetime.now(TR)
    durum = hava_durumu() if durum is None else durum
    sonuc = {}
    for gun_s, d in durum.items():
        if not isinstance(d, dict) or "kapsam" not in d:
            continue
        try:
            gun = datetime.date.fromisoformat(gun_s)
        except ValueError:
            continue
        # tatil haberi en geç tatil gününün sabahı 10:00'a kadar
        if gun < simdi.date() or (gun == simdi.date() and simdi.hour >= 10):
            continue
        for il, ks in d["kapsam"].items():
            t = ks.get("teyit")
            if ks.get("elle"):
                tas = bool(ks.get("tasimali"))
                k = {"tum": tas or not ks.get("ilceler"), "ilceler": [] if tas else list(ks.get("ilceler", [])),
                     "tasimali": tas, "elle": True, "teyit": None}
            elif t and t.get("dogru") is True and t.get("kapsam") in ("il_geneli", "ilceler", "tasimali"):
                k = {"tum": t["kapsam"] in ("il_geneli", "tasimali"), "tasimali": t["kapsam"] == "tasimali",
                     "ilceler": list(t.get("ilceler") or []) if t["kapsam"] == "ilceler" else [],
                     "elle": False, "teyit": t}
            else:
                continue  # teyit edilmemiş / reddedilmiş il paylaşılmaz
            k["tum_acik"] = k["tum"] and not k["tasimali"]
            k["kaynak"] = d.get("iller", {}).get(il, "") or (t or {}).get("kaynak", "")
            sonuc.setdefault(gun_s, {})[il] = k
    return sonuc


def imza(k):
    """Kararların özeti: değişmediyse NeHaberÖzet'in okul işi hiç çalışmaz."""
    sade = {g: {il: [v["tum"], v["tasimali"], sorted(v["ilceler"])] for il, v in iller.items()} for g, iller in k.items()}
    return hashlib.sha1(json.dumps(sade, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


if __name__ == "__main__":
    # İş akışı kapısı: hava botunda yeni/ değişen teyitli karar varsa ya da bekleyen paylaşım varsa calistir=1
    try:
        k = kararlar()
        yeni = imza(k)
    except Exception as e:
        print("Hava botunun okul durumu okunamadı:", e)
        k, yeni = {}, "hata"
    yerel = json.load(open("okul_durum.json", encoding="utf-8")) if os.path.exists("okul_durum.json") else {}
    calis = bool(k) and (yeni != yerel.get("_hava_imza") or yerel.get("_bekleyen"))
    print("Hava botu teyitli kararlar:", {g: list(v) for g, v in k.items()}, "| çalıştır:", calis)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f:
        f.write(f"calistir={'1' if calis else '0'}\n")
