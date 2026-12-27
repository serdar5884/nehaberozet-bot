"""Aynı haber akışında eski ve yeni seçim (paylaşmaz)."""
import sys, threading, bot, bot_eski
H = bot.load_history(); bot.HISTORY = H; bot_eski.HISTORY = H
_r = bot.rank_news
def rn(items, keep, turkiye=False):
    o = _r(items, keep, turkiye)
    if turkiye:
        for x in sorted(o, key=lambda x: -x.get("_puan", 0))[:45]:
            if x.get("_puan", 0) >= 4: print("   aday", x.get("_puan"), "TR " if x.get("_tr") else "DIŞ", x["baslik"][:80], "|", x.get("_olay"))
    return o
bot.rank_news = rn
for ad, w in ((sys.argv[1] + " saat", int(sys.argv[1])),):
    bot.FLASH_WINDOW_HOURS = w
    print(f"\n######## {ad}"); news = bot.collect(w, limit=60)
    f = [dict(x, _kat=c) for c, i in bot_eski._compact(news, per_cat=15).items() for x in i][:90]
    e = bot_eski.turkey_first(bot_eski.summarize_flash(bot_eski.rank_news(f, 12)), "maddeler", "kartlar")
    y = bot.turkey_first(bot.summarize_flash(*bot.flas_adaylari(news)), "maddeler", "kartlar")
    for t, r in (("ESKİ", e), ("YENİ", y)):
        print("GERÇEK KANCA", (bot if t == "YENİ" else bot_eski).kanca_uydur(r["kartlar"], r.get("kanca"))[1]); print(f"== {t} ({len(r['kartlar'])} haber, kanca: {r.get('kanca')})")
        for k, m in zip(r["kartlar"], r["maddeler"]): print(f"  [{'TR' if k.get('turkiye') else 'DIŞ'}] {k['baslik']} | {m}")
