"""
Haftalık Instagram performans raporu
------------------------------------
Son 7 günün gönderilerinin erişim / kaydetme / paylaşım / etkileşim sayılarını Instagram'dan çeker,
gönderi türüne ve saate göre karşılaştırır, Claude'dan kısa öneriler alır ve raporu GitHub'da
"Issue" olarak açar (GitHub uygulaması/e-posta bildirimi gelir). Her Pazar 22:00 gün özetinden sonra
ya da elle: Run workflow -> mode = rapor.
"""
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import requests

import insta

TR_TZ = timezone(timedelta(hours=3))
GUN = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]
TUR = {"REELS": "Reels", "CAROUSEL_ALBUM": "Karusel", "IMAGE": "Fotoğraf", "VIDEO": "Video", "FEED": "Fotoğraf"}


def _get(path, **params):
    r = requests.get(f"{insta.API}/{path}", timeout=30, params=dict(params, access_token=insta.IG_TOKEN))
    j = r.json()
    if not r.ok or "error" in j:
        raise RuntimeError((j.get("error") or {}).get("message", r.text[:200]))
    return j


def _insights(mid):
    for metrics in ("reach,saved,shares,total_interactions,views", "reach,saved,shares,total_interactions"):
        try:
            data = _get(f"{mid}/insights", metric=metrics)["data"]
            return {d["name"]: (d.get("values") or [{}])[0].get("value", d.get("total_value", {}).get("value", 0))
                    for d in data}
        except Exception as e:
            last = e
    raise last


def collect(days=7):
    uid = insta._user_id()
    acc = _get(uid, fields="followers_count,media_count,username")
    since = datetime.now(timezone.utc) - timedelta(days=days)
    posts, url, err = [], f"{uid}/media", None
    params = {"fields": "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count",
              "limit": 50}
    page = _get(url, **params)
    for m in page.get("data", []):
        ts = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if ts < since:
            break
        try:
            ins = _insights(m["id"])
        except Exception as e:
            ins, err = {}, str(e)
        kind = "REELS" if m.get("media_product_type") == "REELS" else m.get("media_type", "")
        cap = (m.get("caption") or "").strip().split("\n")[0][:70]
        posts.append({"tur": TUR.get(kind, kind), "saat": ts.astimezone(TR_TZ), "baslik": cap,
                      "link": m.get("permalink", ""), "begeni": m.get("like_count", 0),
                      "yorum": m.get("comments_count", 0), "erisim": ins.get("reach", 0),
                      "kaydet": ins.get("saved", 0), "paylas": ins.get("shares", 0),
                      "izlenme": ins.get("views", 0), "etkilesim": ins.get("total_interactions", 0)})
    return acc, posts, err


def _slot(h):
    return {9: "10:00", 10: "10:00", 11: "10:00", 13: "14:00", 14: "14:00", 15: "14:00",
            17: "18:00", 18: "18:00", 19: "18:00", 21: "22:00", 22: "22:00", 23: "22:00"}.get(h, f"{h:02d}:00")


def _avg(rows, key):
    return round(sum(r[key] for r in rows) / len(rows)) if rows else 0


def build(acc, posts, err):
    now = datetime.now(TR_TZ)
    rng = f"{(now - timedelta(days=6)):%d.%m} - {now:%d.%m.%Y}"
    L = [f"## 📊 NeHaberÖzet · Haftalık Instagram Raporu ({rng})", "",
         f"**Takipçi:** {acc.get('followers_count', '?')}  ·  **Bu hafta gönderi:** {len(posts)}", ""]
    if err:
        L += [f"> ⚠️ Bazı istatistikler alınamadı: `{err[:160]}`",
              "> Instagram jetonunda **instagram_business_manage_insights** izni yoksa erişim/kaydetme sayıları 0 görünür.", ""]
    if not posts:
        return "\n".join(L + ["Bu hafta gönderi bulunamadı."]), rng
    tot = {k: sum(p[k] for p in posts) for k in ("erisim", "kaydet", "paylas", "begeni", "yorum")}
    L += [f"**Toplam:** {tot['erisim']} erişim · {tot['begeni']} beğeni · {tot['yorum']} yorum · "
          f"{tot['kaydet']} kaydetme · {tot['paylas']} paylaşım", ""]
    L += ["### Türe göre (gönderi başına ortalama)", "| Tür | Gönderi | Erişim | Beğeni | Kaydet | Paylaş |",
          "|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for p in posts:
        by[p["tur"]].append(p)
    for t, rows in sorted(by.items(), key=lambda x: -_avg(x[1], "erisim")):
        L.append(f"| {t} | {len(rows)} | {_avg(rows, 'erisim')} | {_avg(rows, 'begeni')} | "
                 f"{_avg(rows, 'kaydet')} | {_avg(rows, 'paylas')} |")
    L += ["", "### Saate göre (ortalama erişim)", "| Saat | Gönderi | Erişim | Etkileşim |", "|---|---|---|---|"]
    sl = defaultdict(list)
    for p in posts:
        sl[_slot(p["saat"].hour)].append(p)
    for s_, rows in sorted(sl.items()):
        L.append(f"| {s_} | {len(rows)} | {_avg(rows, 'erisim')} | {_avg(rows, 'etkilesim')} |")
    best = sorted(posts, key=lambda p: (p["erisim"], p["etkilesim"]), reverse=True)
    L += ["", "### 🏆 En iyi 5 gönderi"]
    for p in best[:5]:
        L.append(f"- [{p['tur']} · {GUN[p['saat'].weekday()]} {p['saat']:%H:%M}]({p['link']}) {p['baslik']} — "
                 f"**{p['erisim']}** erişim, {p['begeni']} beğeni, {p['kaydet']} kaydet, {p['paylas']} paylaş")
    if len(best) >= 8:
        L += ["", "### 🔻 En zayıf 3 gönderi"]
    for p in (best[-3:] if len(best) >= 8 else []):
        L.append(f"- [{p['tur']} · {GUN[p['saat'].weekday()]} {p['saat']:%H:%M}]({p['link']}) {p['baslik']} — {p['erisim']} erişim")
    return "\n".join(L), rng


def advice(report):
    try:
        from anthropic import Anthropic
        msg = Anthropic().messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"), max_tokens=700,
            messages=[{"role": "user", "content":
                       "Aşağıda otomatik bir Türkçe haber özeti Instagram sayfasının haftalık istatistikleri var. "
                       "Sadece bu rakamlara dayanarak, bota uygulanabilecek en fazla 4 kısa ve somut öneri yaz "
                       "(hangi tür/saat/konu daha iyi gidiyor, neyi azaltıp neyi artırmalı). Rakam az ise bunu söyle, "
                       "kesin sonuç çıkarma. Madde işaretli, Türkçe, toplam 120 kelimeyi geçme.\n\n" + report}])
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    except Exception as e:
        return f"(öneri alınamadı: {e})"


def publish(title, body):
    """GitHub Issue olarak açar; olmazsa en azından Actions özetine ve loga yazar."""
    summ = os.getenv("GITHUB_STEP_SUMMARY")
    if summ:
        with open(summ, "a", encoding="utf-8") as f:
            f.write(body + "\n")
    repo, tok = os.getenv("GITHUB_REPOSITORY"), os.getenv("GITHUB_TOKEN")
    if not (repo and tok):
        print("[rapor] GitHub'a yazılamadı (GITHUB_TOKEN yok), rapor sadece logda")
        return
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", timeout=30,
                      headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
                      json={"title": title, "body": body, "labels": ["rapor"]})
    if r.ok:
        print(f"[rapor] ✅ GitHub'da açıldı: {r.json().get('html_url')}")
    else:
        print(f"[rapor] GitHub'a yazılamadı: {r.status_code} {r.text[:200]}")


def run():
    if not insta.enabled():
        print("[rapor] Instagram ayarlı değil")
        return
    try:
        acc, posts, err = collect()
    except Exception as e:
        print(f"[rapor] ❌ istatistikler alınamadı: {e}")
        return
    report, rng = build(acc, posts, err)
    body = report + "\n\n### 💡 Öneriler\n" + advice(report)
    print(body)
    publish(f"📊 Haftalık Instagram Raporu ({rng})", body)


if __name__ == "__main__":
    run()
