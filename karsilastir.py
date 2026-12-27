import sys, bot
bot.HISTORY = bot.load_history(); w = bot.FLASH_WINDOW_HOURS = int(sys.argv[1])
print(f"######## {w} saat")
flat, adet, dunya = bot.flas_adaylari(bot.collect(w, limit=60))
r = bot.turkey_first(bot.summarize_flash(flat, adet, dunya), "maddeler", "kartlar")
r = bot.kaynaktan_mi(r, flat)
k, h = bot.kanca_uydur(bot.siyaset_sona(r["kartlar"][:adet]), r.get("kanca"))
print("KANCA", h, "| Claude:", r.get("kanca"), "| soru:", r.get("soru"))
for x in k: print(f"  [{'TR' if x.get('turkiye') else 'DIŞ'}] {x['baslik']} | {x.get('metin')}")
