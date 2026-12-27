"""Aynı haber akışında eski ve yeni seçim (paylaşmaz)."""
import sys, threading, bot, bot_eski
H = bot.load_history(); bot.HISTORY = H; bot_eski.HISTORY = H
for ad, w in ((sys.argv[1] + " saat", int(sys.argv[1])),):
    bot.FLASH_WINDOW_HOURS = w
    print(f"\n######## {ad}"); news = bot.collect(w)
    f = [dict(x, _kat=c) for c, i in bot_eski._compact(news, per_cat=15).items() for x in i][:90]
    e = bot_eski.turkey_first(bot_eski.summarize_flash(bot_eski.rank_news(f, 12)), "maddeler", "kartlar")
    y = bot.turkey_first(bot.summarize_flash(*bot.flas_adaylari(news)), "maddeler", "kartlar")
    for t, r in (("ESKİ", e), ("YENİ", y)):
        print(f"== {t} ({len(r['kartlar'])} haber, kanca: {r.get('kanca')})")
        for k, m in zip(r["kartlar"], r["maddeler"]): print(f"  [{'TR' if k.get('turkiye') else 'DIŞ'}] {k['baslik']} | {m}")
