"""GitHub'ın ücretsiz ayda 2000 dakikası bitmesin: bu depoda bu ay kullanılan dakikayı sayar; ana haber botuna ay sonuna kadar gereken pay ayrılınca dakika artmıyorsa Kayseri araması yapılmaz.
Dakika biterse ana haber botu da durur; bu yüzden önce Kayseri işi durur. Sayılamazsa da durur (ücret ve risk yok).
Depo herkese açıksa GitHub dakikası ücretsizdir (DEPO_GIZLI=false): sayılmaz, yalnız ayar.json'a bakılır."""
import datetime
import json
import math
import os
import sys

import insta

UCRETSIZ, PAY = 2000, 30
GUNLUK_IHTIYAC = 40                                         # ana haber + okul tatili işlerinin günde harcadığı dakika (Aralık 2026 ölçümü)
KAYSERI = int(os.getenv("KAYSERI_DAKIKA") or 400)          # yalnız bu iş


def dakika(ay):
    """(depo toplamı, Kayseri) yaklaşık dakika. Çalışma süresinden 8 sn sıra payı düşülür (Aralık 2026'da işlerin gerçek süresiyle ölçüldü)."""
    t = k = 0
    for durum in ("success", "failure", "cancelled"):      # atlanan çalışmalar dakika harcamaz
        for sayfa in range(1, 11):
            r = insta._gh("GET", "actions/runs", "dakika sayımı", params={
                "created": f">={ay}", "status": durum, "per_page": 100, "page": sayfa})["workflow_runs"]
            for x in r:
                a, b = (datetime.datetime.fromisoformat(x[z].replace("Z", "+00:00")) for z in ("run_started_at", "updated_at"))
                d = max(1, math.ceil(((b - a).total_seconds() - 8) / 60))
                t += d
                k += d if x["path"].endswith("/kayseri.yml") else 0
            if len(r) < 100:
                break
    return t, k


def _yaz(devam):
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"devam={int(devam)}\n")


def main():
    simdi = datetime.datetime.now(datetime.timezone.utc)
    ay_sonu = (simdi.replace(day=28) + datetime.timedelta(days=4)).replace(day=1) - datetime.timedelta(days=1)
    kalan = (ay_sonu.date() - simdi.date()).days + 1 - simdi.hour / 24
    sinir = round(UCRETSIZ - PAY - GUNLUK_IHTIYAC * kalan)      # ay sonuna kadar ana botun ihtiyacı ayrılır, artanı Kayseri kullanır
    try:
        with open(os.path.join(os.path.dirname(__file__), "ayar.json"), encoding="utf-8") as f:
            acik = json.load(f).get("acik") is True
        if acik and os.getenv("DEPO_GIZLI") == "false":
            print("[bütçe] açık; depo herkese açık, dakika sınırı yok -> devam")
            return _yaz(True)
        t, k = dakika(simdi.strftime("%Y-%m-01")) if acik else (0, 0)
        uygun = acik and k < KAYSERI and t < sinir
        print(f"[bütçe] {'açık' if acik else 'KAPALI (ayar.json)'}; bu ay yaklaşık {t} dk (Kayseri {k}); sınır {sinir} / {KAYSERI} -> {'devam' if uygun else 'DUR'}")
    except Exception as e:
        uygun = False
        print("[bütçe] sayılamadı, bu tarama atlandı:", insta._gizle(e)[:200])
    _yaz(uygun)


if __name__ == "__main__":
    sys.exit(main())
