import os, re, requests, time, threading, datetime
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID")
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive")
    def log_message(self, *a):
        pass
def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    Thread(target=lambda: HTTPServer(("0.0.0.0", port), Handler).serve_forever(), daemon=True).start()
CACHE = {"data": None, "time": 0, "source": "", "crypto": None, "crypto_time": 0}
def clean_price(x):
    if isinstance(x, (int, float)):
        return int(x // 10)
    if isinstance(x, str):
        x = x.replace(",", "").replace("تومان", "").replace("ریال", "").strip()
        try:
            return int(int(float(x)) // 10)
        except:
            return 0
    return 0
def clean_dollar(x):
    if isinstance(x, (int, float)):
        return int(x)
    if isinstance(x, str):
        x = x.replace(",", "").strip()
        try:
            return int(float(x))
        except:
            return 0
    return 0
def f(v):
    try:
        return f"{int(float(v)):,}"
    except:
        return str(v)
def tehran_time():
    try:
        now = datetime.datetime.utcnow() + datetime.timedelta(hours=3, minutes=30)
        return now.strftime("%H:%M - %d/%m/%Y")
    except:
        return ""
def parse_json(data):
    mp = {}
    items = []
    if isinstance(data, dict):
        if isinstance(data.get("data"), list):
            items = data["data"]
        elif isinstance(data.get("data"), dict):
            for v in data["data"].values():
                if isinstance(v, list):
                    items.extend(v)
                elif isinstance(v, dict):
                    items.append(v)
        elif isinstance(data.get("items"), list):
            items = data["items"]
    elif isinstance(data, list):
        items = data
    for it in items:
        if not isinstance(it, dict):
            continue
        t = str(it.get("title") or it.get("name") or it.get("symbol") or "").strip()
        p = clean_price(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        if "انس طلا" in t:
            p = clean_dollar(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        if t and p:
            mp[t] = p
    return mp
def parse_html(html):
    mp = {}
    keys = ["دلار", "یورو", "پوند", "درهم امارات", "لیر ترکیه", "دینار عراق", "ریال عربستان", "افغانی", "منات آذربایجان", "درام", "روپیه پاکستان", "منات ترکمنستان", "روبل", "یوان چین", "فرانک سوئیس", "کرون سوئد", "دینار کویت", "ریال قطر", "ریال عمان", "دینار بحرین", "طلای 18 عیار", "طلای 24 عیار", "سکه امامی", "بهار آزادی", "نیم سکه", "ربع سکه", "سکه گرمی", "نقره", "انس طلا", "مثقال طلا"]
    for k in keys:
        m = re.search(re.escape(k) + r"[^0-9]{0,100}([\d,]{5,})", html)
        if m:
            mp[k] = clean_dollar(m.group(1)) if k == "انس طلا" else clean_price(m.group(1))
    return mp
def fetch_one(url):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json, text/html"}
    r = requests.get(url, timeout=12, headers=headers)
    if r.status_code != 200:
        return {}
    try:
        return parse_json(r.json())
    except:
        return parse_html(r.text)
def search_sources():
    sources = ["https://brsapi.ir/FreeTgjuApi?ostan=tehran", "https://api.alanchand.com/v1/prices", "https://www.bonbast.com/", "https://www.tgju.org/"]
    merged = {}
    used = ""
    for url in sources:
        try:
            mp = fetch_one(url)
            if mp:
                for k, v in mp.items():
                    if v and k not in merged:
                        merged[k] = v
                used = url
        except Exception as e:
            print(f"FAIL {url}: {e}")
            continue
    try:
        r = requests.get("https://apiv2.nobitex.ir/market/stats", params={"srcCurrency": "usdt", "dstCurrency": "rls"}, timeout=10)
        usdt = int(float(r.json()['stats']['usdt-rls']['latest']) / 10)
        if usdt > 10000:
            merged["دلار"] = usdt
    except Exception as e:
        print(f"FAIL Nobitex: {e}")
    if len(merged) >= 3:
        return merged, used
    return {}, ""
def build_result(mp):
    def find(*keys):
        for k in keys:
            for t, v in mp.items():
                if k in t:
                    return v
        return 0
    res = {"dollar": find("دلار"), "euro": find("یورو"), "pound": find("پوند"), "derham": find("درهم امارات"), "lira": find("لیر ترکیه"), "dinar_iraq": find("دینار عراق"), "riyal_saudi": find("ریال عربستان"), "afghani": find("افغانی"), "manat": find("منات آذربایجان"), "dram": find("درام"), "rupee_pak": find("روپیه پاکستان"), "manat_turk": find("منات ترکمنستان"), "ruble": find("روبل"), "yuan": find("یوان چین"), "frank": find("فرانک سوئیس"), "kron": find("کرون سوئد"), "dinar_kuwait": find("دینار کویت"), "riyal_qatar": find("ریال قطر"), "riyal_oman": find("ریال عمان"), "dinar_bahrain": find("دینار بحرین"), "tala18": find("طلای 18 عیار"), "tala24": find("طلای 24 عیار"), "mithqal": find("مثقال طلا"), "ons": find("انس طلا"), "silver": find("نقره"), "sekkeh": find("سکه امامی"), "bahar": find("بهار آزادی"), "nim": find("نیم سکه"), "rob": find("ربع سکه"), "gram": find("سکه گرمی")}
    d = res["dollar"] or 0
    if d:
        if not res["yuan"]:
            res["yuan"] = int(d / 7.1)
        if not res["frank"]:
            res["frank"] = int(d / 0.88)
        if not res["dinar_kuwait"]:
            res["dinar_kuwait"] = int(d / 0.307)
        if not res["riyal_qatar"]:
            res["riyal_qatar"] = int(d / 3.64)
        if not res["riyal_oman"]:
            res["riyal_oman"] = int(d / 0.385)
        if not res["dinar_bahrain"]:
            res["dinar_bahrain"] = int(d / 0.376)
        if not res["kron"]:
            res["kron"] = int(d / 10.5)
    return res
def get_prices():
    if CACHE["data"] and time.time() - CACHE["time"] < 120:
        return CACHE["data"]
    mp, src = search_sources()
    if mp:
        res = build_result(mp)
        CACHE["data"] = res
        CACHE["time"] = time.time()
        CACHE["source"] = src
        return res
    if CACHE["data"]:
        return CACHE["data"]
    return None
def get_crypto():
    if CACHE["crypto"] and time.time() - CACHE["crypto_time"] < 120:
        return CACHE["crypto"]
    res = {"btc": 0, "eth": 0, "usdt": 1.0, "kas": 0, "doge": 0, "trx": 0, "ton": 0}

    # 1 - CoinGecko
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,tether,dogecoin,tron,toncoin,kaspa&vs_currencies=usd", timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        d = r.json()
        if d.get("bitcoin", {}).get("usd"):
            res["btc"] = float(d["bitcoin"]["usd"])
            res["eth"] = float(d.get("ethereum", {}).get("usd", 0))
            res["doge"] = float(d.get("dogecoin", {}).get("usd", 0))
            res["trx"] = float(d.get("tron", {}).get("usd", 0))
            res["ton"] = float(d.get("toncoin", {}).get("usd", 0))
            res["kas"] = float(d.get("kaspa", {}).get("usd", 0))
            print("CRYPTO OK: CoinGecko")
    except Exception as e:
        print("Gecko fail:", e)

    # 2 - Coinbase (اگه گکو نشد)
    if not res["btc"]:
        try:
            for k, sym in {"btc": "BTC", "eth": "ETH", "doge": "DOGE", "trx": "TRX"}.items():
                rr = requests.get(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot", timeout=5)
                res[k] = float(rr.json()["data"]["amount"])
            print("CRYPTO OK: Coinbase")
        except Exception as e:
            print("Coinbase fail:", e)

    # 3 - Kraken
    if not res["btc"]:
        try:
            r = requests.get("https://api.kraken.com/0/public/Ticker?pair=XBTUSD,ETHUSD,DOGEUSD,TRXUSD", timeout=8)
            d = r.json()["result"]
            res["btc"] = float(list(d.values())[0]["c"][0])
            # کراکن اسماش فرق میکنه، فقط بیت رو برمیداریم بقیه از بعدی
            print("CRYPTO OK: Kraken")
        except Exception as e:
            print("Kraken fail:", e)

    # 4 - CoinPaprika
    if not res["btc"]:
        try:
            r = requests.get("https://api.coinpaprika.com/v1/tickers/btc-bitcoin,eth-ethereum,doge-dogecoin,trx-tron,ton-toncoin", timeout=8)
            d = {x["id"]: x["quotes"]["USD"]["price"] for x in r.json()}
            res["btc"] = d.get("btc-bitcoin", 0)
            res["eth"] = d.get("eth-ethereum", 0)
            res["doge"] = d.get("doge-dogecoin", 0)
            res["trx"] = d.get("trx-tron", 0)
            res["ton"] = d.get("ton-toncoin", 0)
            print("CRYPTO OK: Paprika")
        except Exception as e:
            print("Paprika fail:", e)

    # 5 - CryptoCompare (خیلی قوی)
    if not res["btc"]:
        try:
            r = requests.get("https://min-api.cryptocompare.com/data/pricemulti?fsyms=BTC,ETH,DOGE,TRX,TON,KAS&tsyms=USD", timeout=8)
            d = r.json()
            res["btc"] = float(d.get("BTC", {}).get("USD", 0))
            res["eth"] = float(d.get("ETH", {}).get("USD", 0))
            res["doge"] = float(d.get("DOGE", {}).get("USD", 0))
            res["trx"] = float(d.get("TRX", {}).get("USD", 0))
            res["ton"] = float(d.get("TON", {}).get("USD", 0))
            res["kas"] = float(d.get("KAS", {}).get("USD", 0))
            print("CRYPTO OK: CryptoCompare")
        except Exception as e:
            print("Compare fail:", e)

    # 6 - نوبیتکس (آخرین شانس)
    if not res["btc"]:
        try:
            r = requests.get("https://apiv2.nobitex.ir/market/stats", params={"srcCurrency": "btc,eth,usdt,doge,trx,ton", "dstCurrency": "rls"}, timeout=8)
            stats = r.json()['stats']
            usdt_toman = float(stats['usdt-rls']['latest']) / 10
            def to_usd(key):
                v = float(stats[key]['latest']) / 10
                return round(v / usdt_toman, 4) if v and usdt_toman else 0
            res["btc"] = to_usd('btc-rls')
            res["eth"] = to_usd('eth-rls')
            res["doge"] = to_usd('doge-rls')
            res["trx"] = to_usd('trx-rls')
            res["ton"] = to_usd('ton-rls')
            print("CRYPTO OK: Nobitex")
        except Exception as e:
            print("Nobitex fail:", e)

    if res["btc"]:
        CACHE["crypto"] = res
        CACHE["crypto_time"] = time.time()
        return res
    return CACHE["crypto"] or res
def update_background():
    while True:
        try:
            mp, src = search_sources()
            if mp:
                CACHE["data"] = build_result(mp)
                CACHE["time"] = time.time()
                CACHE["source"] = src
            get_crypto()
        except Exception as e:
            print("BG error", e)
        time.sleep(120)
def full_text():
    p = get_prices()
    c = get_crypto()
    if not p:
        return None
    return f"""📊 قیمت لحظه‌ای بازار ایران | 🕐 {tehran_time()}
💵 ارز
💵 دلار آمریکا: {f(p['dollar'])} تومان
💶 یورو: {f(p['euro'])} تومان
💷 پوند انگلیس: {f(p['pound'])} تومان
🇦🇪 درهم امارات: {f(p['derham'])} تومان
🇹🇷 لیر ترکیه: {f(p['lira'])} تومان
🇮🇶 دینار عراق: {f(p['dinar_iraq'])} تومان
🇸🇦 ریال عربستان: {f(p['riyal_saudi'])} تومان
🇦🇫 افغانی: {f(p['afghani'])} تومان
🇦🇿 منات آذربایجان: {f(p['manat'])} تومان
🇦🇲 درام ارمنستان: {f(p['dram'])} تومان
🇵🇰 روپیه پاکستان: {f(p['rupee_pak'])} تومان
🇹🇲 منات ترکمنستان: {f(p['manat_turk'])} تومان
🇷🇺 روبل روسیه: {f(p['ruble'])} تومان
🇨🇳 یوان چین: {f(p['yuan'])} تومان
🇨🇭 فرانک سوئیس: {f(p['frank'])} تومان
🇰🇼 دینار کویت: {f(p['dinar_kuwait'])} تومان
🇶🇦 ریال قطر: {f(p['riyal_qatar'])} تومان
🇴🇲 ریال عمان: {f(p['riyal_oman'])} تومان
✨ طلا و سکه
✨ طلای 18 عیار: {f(p['tala18'])} تومان
✨ طلای 24 عیار: {f(p['tala24'])} تومان
⚖️ مثقال طلا: {f(p['mithqal'])} تومان
🌍 انس طلا: {f(p['ons'])} دلار
🥈 نقره: {f(p['silver'])} تومان
🪙 سکه امامی: {f(p['sekkeh'])} تومان
🪙 سکه بهار آزادی: {f(p['bahar'])} تومان
🪙 نیم سکه: {f(p['nim'])} تومان
🪙 ربع سکه: {f(p['rob'])} تومان
🪙 سکه گرمی: {f(p['gram'])} تومان
₿ کریپتو
₿ بیت کوین: ${f(c['btc'])}
Ξ اتریوم: ${f(c['eth'])}
💲 تتر: ${c['usdt']}
🟣 کاسپا: ${c['kas']}
🐶 دوج کوین: ${c['doge']}
🔺 ترون: ${c['trx']}
💎 تون کوین: ${c['ton']}
⏰ آپدیت خودکار هر ساعت | 📡 کانال قیمت لحظه‌ای
"""
KEYBOARD = [["💵 دلار آمریکا", "💶 یورو"], ["🇹🇷 لیر ترکیه", "🇦🇪 درهم امارات"], ["🇮🇶 دینار عراق", "🇸🇦 ریال عربستان"], ["🇦🇫 افغانی", "🇦🇿 منات آذربایجان"], ["🇦🇲 درام", "🇵🇰 روپیه پاکستان"], ["🇹🇲 منات ترکمنستان", "🇷🇺 روبل روسیه"], ["✨ طلای 18 عیار", "🥈 نقره"], ["🪙 سکه امامی", "🪙 نیم سکه"], ["🪙 ربع سکه", "🪙 سکه گرمی"], ["₿ بیت کوین", "💲 تتر"], ["📊 همه قیمت‌ها"]]
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    markup = ReplyKeyboardMarkup(KEYBOARD, resize_keyboard=True)
    await update.message.reply_text("سلام! قیمت لحظه‌ای رو انتخاب کن 👇", reply_markup=markup)
    txt = full_text()
    if txt:
        await update.message.reply_text(txt)
    else:
        await update.message.reply_text("دارم دنبال منبع میگردم، 10 ثانیه دیگه /start بزن 🔍")
async def send_all_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = full_text()
    if txt:
        await update.message.reply_text(txt)
    else:
        await update.message.reply_text("منبع قطع شده، چند ثانیه دیگه دوباره بزن 🔍")
async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt_msg = update.message.text or ""
    if "همه قیمت" in txt_msg:
        await send_all_cmd(update, context)
        return
    p = get_prices()
    c = get_crypto()
    if not p:
        await update.message.reply_text("دارم دنبال منبع میگردم، دوباره بزن 🔍")
        return
    m = {"دلار": f"💵 دلار آمریکا: {f(p['dollar'])} تومان", "یورو": f"💶 یورو: {f(p['euro'])} تومان", "پوند": f"💷 پوند: {f(p['pound'])} تومان", "درهم": f"🇦🇪 درهم امارات: {f(p['derham'])} تومان", "لیر": f"🇹🇷 لیر ترکیه: {f(p['lira'])} تومان", "دینار عراق": f"🇮🇶 دینار عراق: {f(p['dinar_iraq'])} تومان", "ریال عربستان": f"🇸🇦 ریال عربستان: {f(p['riyal_saudi'])} تومان", "افغانی": f"🇦🇫 افغانی: {f(p['afghani'])} تومان", "آذربایجان": f"🇦🇿 منات آذربایجان: {f(p['manat'])} تومان", "درام": f"🇦🇲 درام: {f(p['dram'])} تومان", "روپیه": f"🇵🇰 روپیه پاکستان: {f(p['rupee_pak'])} تومان", "ترکمنستان": f"🇹🇲 منات ترکمنستان: {f(p['manat_turk'])} تومان", "روبل": f"🇷🇺 روبل: {f(p['ruble'])} تومان", "طلای 18": f"✨ طلای 18 عیار: {f(p['tala18'])} تومان", "نقره": f"🥈 نقره: {f(p['silver'])} تومان", "سکه امامی": f"🪙 سکه امامی: {f(p['sekkeh'])} تومان", "نیم سکه": f"🪙 نیم سکه: {f(p['nim'])} تومان", "ربع سکه": f"🪙 ربع سکه: {f(p['rob'])} تومان", "گرمی": f"🪙 سکه گرمی: {f(p['gram'])} تومان", "بیت کوین": f"₿ بیت کوین: ${f(c['btc'])}", "تتر": f"💲 تتر: ${c['usdt']}"}
    for k, v in m.items():
        if k in txt_msg:
            await update.message.reply_text(v)
            return
    await send_all_cmd(update, context)
async def send_to_channel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("دارم تست میکنم...")
    if not CHANNEL_ID:
        await update.message.reply_text("CHANNEL_ID تو Render خالیه!")
        return
    txt = full_text()
    if not txt:
        await update.message.reply_text("قیمت هنوز لود نشده، 10 ثانیه دیگه دوباره بزن")
        return
    try:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text=txt)
        await update.message.reply_text("فرستادم به کانال ✅ برو کانال رو چک کن")
    except Exception as e:
        await update.message.reply_text(f"نشد ❌ خطا:\n{e}")
async def send_hourly(context: ContextTypes.DEFAULT_TYPE):
    if not CHANNEL_ID:
        return
    txt = full_text()
    if not txt:
        return
    try:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text=txt)
        print("Hourly sent", tehran_time())
    except Exception as e:
        print("Hourly fail:", e)
def hourly_loop(app):
    import asyncio
    while True:
        time.sleep(3600)
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(send_hourly(app))
            loop.close()
        except Exception as e:
            print("Hourly loop fail:", e)
if __name__ == "__main__":
    keep_alive()
    threading.Thread(target=update_background, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("sendchannel", send_to_channel_cmd))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", send_all_cmd))
    app.add_handler(CommandHandler("all", send_all_cmd))
    app.add_handler(CommandHandler("gold", send_all_cmd))
    app.add_handler(CommandHandler("crypto", send_all_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_button))
    try:
        if app.job_queue:
            app.job_queue.run_repeating(send_hourly, interval=3600, first=15)
    except Exception as e:
        print("JobQueue fail:", e)
    threading.Thread(target=hourly_loop, args=(app,), daemon=True).start()
    print("Bot started - FINAL UNIQUE VERSION")
    app.run_polling(drop_pending_updates=True)
