"""GitHub'ın ücretsiz ayda 2000 dakikası bitmesin: bu depoda bu ay kullanılan dakikayı sayar, sınıra gelince Kayseri aramasını durdurur.
Dakika biterse ana haber botu da durur; bu yüzden önce Kayseri işi durur. Sayılamazsa da durur (ücret ve risk yok)."""
import datetime
import math
import os
import sys

import insta

TOPLAM = int(os.getenv("AYLIK_DAKIKA") or 1800)            # deponun tamamı
KAYSERI = int(os.getenv("KAYSERI_DAKIKA") or 400)          # yalnız bu iş


def dakika(akis, ay):
    t = 0
    for durum in ("success", "failure", "cancelled"):      # atlanan çalışmalar dakika harcamaz
        for sayfa in range(1, 11):
            r = insta._gh("GET", f"actions/workflows/{akis}/runs", "dakika sayımı", params={
                "created": f">={ay}", "status": durum, "per_page": 100, "page": sayfa})["workflow_runs"]
            for x in r:
                a, b = (datetime.datetime.fromisoformat(x[k].replace("Z", "+00:00")) for k in ("run_started_at", "updated_at"))
                t += max(1, math.ceil((b - a).total_seconds() / 60))
            if len(r) < 100:
                break
    return t


def main():
    ay = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-01")
    try:
        k = dakika("kayseri.yml", ay)
        t = k + sum(dakika(a, ay) for a in ("gunluk-haber.yml", "okul-tatili.yml"))
        uygun = k < KAYSERI and t < TOPLAM
        print(f"[bütçe] bu ay yaklaşık {t} dk (Kayseri {k}); sınır {TOPLAM} / {KAYSERI} -> {'devam' if uygun else 'DUR'}")
    except Exception as e:
        uygun = False
        print("[bütçe] sayılamadı, bu tarama atlandı:", insta._gizle(e)[:200])
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"devam={int(uygun)}\n")


if __name__ == "__main__":
    sys.exit(main())
