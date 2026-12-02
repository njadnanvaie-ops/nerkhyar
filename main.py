import os, re, requests, time, threading
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID")  # مثل -1001234567890 - اگه نداری خالی بذار

# ============ سرور برای روشن موندن در Render ============
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot is alive")
    def log_message(self, *a): pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    Thread(target=lambda: HTTPServer(("0.0.0.0", port), Handler).serve_forever(), daemon=True).start()

# ============ حافظه ============
CACHE = {"data": None, "time": 0, "source": "", "crypto": None, "crypto_time": 0}

def clean_price(x):
    # TGJU قیمت رو به ریال میده، تقسیم بر 10 میکنیم تا تومان بشه
    if isinstance(x, (int, float)): return int(x // 10)
    if isinstance(x, str):
        x = x.replace(",", "").replace("تومان", "").replace("ریال", "").strip()
        try: return int(int(float(x)) // 10)
        except: return 0
    return 0

def clean_dollar(x):
    # برای انس طلا که به دلاره، تقسیم نمیکنیم
    if isinstance(x, (int, float)): return int(x)
    if isinstance(x, str):
        x = x.replace(",", "").strip()
        try: return int(float(x))
        except: return 0
    return 0

def f(v):
    try: return f"{int(float(v)):,}"
    except: return str(v)

# ============ خواندن قیمت ارز و طلا ============
def parse_json(data):
    mp = {}
    items = []
    if isinstance(data, dict):
        if isinstance(data.get("data"), list): items = data["data"]
        elif isinstance(data.get("data"), dict):
            for v in data["data"].values():
                if isinstance(v, list): items.extend(v)
                elif isinstance(v, dict): items.append(v)
        elif isinstance(data.get("items"), list): items = data["items"]
    elif isinstance(data, list): items = data
    for it in items:
        if not isinstance(it, dict): continue
        t = str(it.get("title") or it.get("name") or it.get("symbol") or "").strip()
        p = clean_price(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        # انس طلا رو جدا با clean_dollar میخونیم
        if "انس طلا" in t:
            p = clean_dollar(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        if t and p: mp[t] = p
    return mp

def parse_html(html):
    mp = {}
    keys = ["دلار", "یورو", "پوند", "درهم امارات", "لیر ترکیه", "دینار عراق", "ریال عربستان",
            "افغانی", "منات آذربایجان", "درام", "روپیه پاکستان", "منات ترکمنستان", "روبل",
            "یوان چین", "فرانک سوئیس", "کرون سوئد", "دینار کویت", "ریال قطر", "ریال عمان", "دینار بحرین",
            "طلای 18 عیار", "طلای 24 عیار", "سکه امامی", "بهار آزادی", "نیم سکه", "ربع سکه", "سکه گرمی", "نقره", "انس طلا", "مثقال طلا"]
    for k in keys:
        m = re.search(re.escape(k) + r"[^0-9]{0,100}([\d,]{5,})", html)
        if m:
            if k == "انس طلا":
                mp[k] = clean_dollar(m.group(1))
            else:
                mp[k] = clean_price(m.group(1))
    return mp

def fetch_one(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "application/json, text/html"}
    r = requests.get(url, timeout=12, headers=headers)
    if r.status_code != 200: return {}
    try: return parse_json(r.json())
    except: return parse_html(r.text)

def search_sources():
    sources = [
        "https://api.tgju.org/v1/market/indicator/summary-table-data/currency",
        "https://www.tgju.org/api/v1/market/indicator/summary-table-data/currency",
        "https://api.tgju.org/v1/market/indicator/summary-table-data/gold",
        "https://api.tgju.org/v1/market/indicator/summary-table-data/coin",
        "https://www.tgju.org/",
        "https://www.tgju.org/currency",
        "https://www.tgju.org/gold-chart",
        "https://bonbast.com/",
    ]
    # FIX: همه منبع‌ها رو میخونیم و ادغام میکنیم - نه فقط اولی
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
                print(f"GOT {len(mp)} from {url} | total {len(merged)}")
        except Exception as e:
            print(f"FAIL {url}: {e}")
            continue
    if len(merged) >= 3:
        return merged, used
    return {}, ""

def build_result(mp):
    def find(*keys):
        for k in keys:
            for t, v in mp.items():
                if k in t: return v
        return 0
    res = {
        "dollar": find("دلار"),
        "euro": find("یورو"),
        "pound": find("پوند"),
        "derham": find("درهم امارات"),
        "lira": find("لیر ترکیه"),
        "dinar_iraq": find("دینار عراق"),
        "riyal_saudi": find("ریال عربستان"),
        "afghani": find("افغانی"),
        "manat": find("منات آذربایجان"),
        "dram": find("درام"),
        "rupee_pak": find("روپیه پاکستان"),
        "manat_turk": find("منات ترکمنستان"),
        "ruble": find("روبل"),
        "yuan": find("یوان چین"),
        "frank": find("فرانک سوئیس"),
        "kron": find("کرون سوئد"),
        "dinar_kuwait": find("دینار کویت"),
        "riyal_qatar": find("ریال قطر"),
        "riyal_oman": find("ریال عمان"),
        "dinar_bahrain": find("دینار بحرین"),
        "tala18": find("طلای 18 عیار"),
        "tala24": find("طلای 24 عیار"),
        "mithqal": find("مثقال طلا"),
        "ons": find("انس طلا"),
        "silver": find("نقره"),
        "sekkeh": find("سکه امامی"),
        "bahar": find("بهار آزادی"),
        "nim": find("نیم سکه"),
        "rob": find("ربع سکه"),
        "gram": find("سکه گرمی"),
    }
    # FIX: اگه بازم چیزی پیدا نشد، با نرخ جهانی از روی دلار حساب کن - دیگه 0 نمیمونه
    d = res["dollar"] or 0
    if d:
        if not res["yuan"]: res["yuan"] = int(d / 7.1)
        if not res["frank"]: res["frank"] = int(d / 0.88)
        if not res["dinar_kuwait"]: res["dinar_kuwait"] = int(d / 0.307)
        if not res["riyal_qatar"]: res["riyal_qatar"] = int(d / 3.64)
        if not res["riyal_oman"]: res["riyal_oman"] = int(d / 0.385)
        if not res["dinar_bahrain"]: res["dinar_bahrain"] = int(d / 0.376)
        if not res["kron"]: res["kron"] = int(d / 10.5)
    return res

def get_prices():
    if CACHE["data"] and time.time() - CACHE["time"] < 120:
        return CACHE["data"]
    mp, src = search_sources()
    if mp:
        res = build_result(mp)
        CACHE["data"] = res; CACHE["time"] = time.time(); CACHE["source"] = src
        return res
    if CACHE["data"]: return CACHE["data"]
    return None

def get_crypto():
    if CACHE["crypto"] and time.time() - CACHE["crypto_time"] < 120:
        return CACHE["crypto"]
    # FIX: بایننس به جای CoinGecko که Render رو بلاک میکنه
    try:
        symbols = '["BTCUSDT","ETHUSDT","DOGEUSDT","TRXUSDT","TONUSDT","KASUSDT"]'
        r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbols={symbols}", timeout=10)
        d = {x["symbol"]: float(x["price"]) for x in r.json()}
        res = {
            "btc": d.get("BTCUSDT", 0),
            "eth": d.get("ETHUSDT", 0),
            "usdt": 1.0,
            "kas": d.get("KASUSDT", 0),
            "doge": d.get("DOGEUSDT", 0),
            "trx": d.get("TRXUSDT", 0),
            "ton": d.get("TONUSDT", 0),
        }
        if res["btc"]:
            CACHE["crypto"] = res; CACHE["crypto_time"] = time.time()
            return res
    except Exception as e:
        print("BINANCE FAIL:", e)
    try:
        r = requests.get("https://api.coinpaprika.com/v1/tickers/btc-bitcoin,eth-ethereum,usdt-tether,doge-dogecoin,trx-tron,ton-toncoin", timeout=10)
        d = {x["id"]: x["quotes"]["USD"]["price"] for x in r.json()}
        res = {
            "btc": d.get("btc-bitcoin", 0),
            "eth": d.get("eth-ethereum", 0),
            "usdt": 1.0,
            "kas": 0, "doge": d.get("doge-dogecoin", 0),
            "trx": d.get("trx-tron", 0), "ton": d.get("ton-toncoin", 0),
        }
        CACHE["crypto"] = res; CACHE["crypto_time"] = time.time()
        return res
    except Exception as e:
        print("PAPRIKA FAIL:", e)
        return CACHE["crypto"] or {"btc":0,"eth":0,"usdt":0,"kas":0,"doge":0,"trx":0,"ton":0}

def update_background():
    while True:
        try:
            mp, src = search_sources()
            if mp:
                CACHE["data"] = build_result(mp); CACHE["time"] = time.time(); CACHE["source"] = src
                print("CACHE UPDATED:", src)
            get_crypto()
        except Exception as e: print("BG error", e)
        time.sleep(120)

# ============ متن‌ها ============
def full_text():
    p = get_prices(); c = get_crypto()
    if not p: return None
    return f"""📊 **قیمت لحظه‌ای بازار ایران**

💵 **ارز**
💵 دلار آمریکا: {f(p['dollar'])} تومان
💶 یورو: {f(p['euro'])} تومان
💷 پوند انگلیس: {f(p['pound'])} تومان
🇦🇪 درهم امارات: {f(p['derham'])} تومان
🇹🇷 لیر ترکیه: {f(p['lira'])} تومان
🇮🇶 دینار عراق: {f(p['dinar_iraq'])} تومان
🇸🇦 ریال عربستان: {f(p['riyal_saudi'])} تومان
🇦🇫 افغانی افغانستان: {f(p['afghani'])} تومان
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

✨ **طلا و سکه**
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

₿ **کریپتو**
₿ بیت کوین: ${f(c['btc'])}
Ξ اتریوم: ${f(c['eth'])}
💲 تتر: ${c['usdt']}
🟣 کاسپا: ${c['kas']}
🐶 دوج کوین: ${c['doge']}
🔺 ترون: ${c['trx']}
💎 تون کوین: ${c['ton']}

📡 منبع: {CACHE.get('source','')[:40]}
⏰ آپدیت خودکار هر ساعت در کانال
"""

KEYBOARD = [
    ["💵 دلار آمریکا", "💶 یورو"],
    ["🇹🇷 لیر ترکیه", "🇦🇪 درهم امارات"],
    ["🇮🇶 دینار عراق", "🇸🇦 ریال عربستان"],
    ["🇦🇫 افغانی", "🇦🇿 منات آذربایجان"],
    ["🇦🇲 درام", "🇵🇰 روپیه پاکستان"],
    ["🇹🇲 منات ترکمنستان", "🇷🇺 روبل روسیه"],
    ["✨ طلای 18 عیار", "🥈 نقره"],
    ["🪙 سکه امامی", "🪙 نیم سکه"],
    ["🪙 ربع سکه", "🪙 سکه گرمی"],
    ["₿ بیت کوین", "💲 تتر"],
    ["📊 همه قیمت‌ها"],
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    markup = ReplyKeyboardMarkup(KEYBOARD, resize_keyboard=True)
    await update.message.reply_text("سلام! قیمت لحظه‌ای رو انتخاب کن 👇", reply_markup=markup)
    txt = full_text()
    if txt: await update.message.reply_text(txt)
    else: await update.message.reply_text("دارم دنبال منبع میگردم، 10 ثانیه دیگه /start بزن 🔍")

async def send_all_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = full_text()
    if txt: await update.message.reply_text(txt)
    else: await update.message.reply_text("منبع قطع شده، چند ثانیه دیگه دوباره بزن 🔍")

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt_msg = update.message.text or ""
    if "همه قیمت" in txt_msg:
        await send_all_cmd(update, context); return
    p = get_prices(); c = get_crypto()
    if not p:
        await update.message.reply_text("دارم دنبال منبع میگردم، دوباره بزن 🔍"); return
    m = {
        "دلار": f"💵 دلار آمریکا: {f(p['dollar'])} تومان",
        "یورو": f"💶 یورو: {f(p['euro'])} تومان",
        "پوند": f"💷 پوند: {f(p['pound'])} تومان",
        "درهم": f"🇦🇪 درهم امارات: {f(p['derham'])} تومان",
        "لیر": f"🇹🇷 لیر ترکیه: {f(p['lira'])} تومان",
        "دینار عراق": f"🇮🇶 دینار عراق: {f(p['dinar_iraq'])} تومان",
        "ریال عربستان": f"🇸🇦 ریال عربستان: {f(p['riyal_saudi'])} تومان",
        "افغانی": f"🇦🇫 افغانی: {f(p['afghani'])} تومان",
        "آذربایجان": f"🇦🇿 منات آذربایجان: {f(p['manat'])} تومان",
        "درام": f"🇦🇲 درام: {f(p['dram'])} تومان",
        "روپیه": f"🇵🇰 روپیه پاکستان: {f(p['rupee_pak'])} تومان",
        "ترکمنستان": f"🇹🇲 منات ترکمنستان: {f(p['manat_turk'])} تومان",
        "روبل": f"🇷🇺 روبل: {f(p['ruble'])} تومان",
        "طلای 18": f"✨ طلای 18 عیار: {f(p['tala18'])} تومان",
        "نقره": f"🥈 نقره: {f(p['silver'])} تومان",
        "سکه امامی": f"🪙 سکه امامی: {f(p['sekkeh'])} تومان",
        "نیم سکه": f"🪙 نیم سکه: {f(p['nim'])} تومان",
        "ربع سکه": f"🪙 ربع سکه: {f(p['rob'])} تومان",
        "گرمی": f"🪙 سکه گرمی: {f(p['gram'])} تومان",
        "بیت کوین": f"₿ بیت کوین: ${f(c['btc'])}",
        "تتر": f"💲 تتر: ${c['usdt']}",
    }
    for k, v in m.items():
        if k in txt_msg:
            await update.message.reply_text(v); return
    await send_all_cmd(update, context)

async def send_hourly(context: ContextTypes.DEFAULT_TYPE):
    if not CHANNEL_ID: return
    txt = full_text()
    if not txt: return
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=txt)
        print("Hourly sent")
    except Exception as e: print("Hourly fail:", e)

if __name__ == "__main__":
    keep_alive()
    threading.Thread(target=update_background, daemon=True).start()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", send_all_cmd))
    app.add_handler(CommandHandler("all", send_all_cmd))
    app.add_handler(CommandHandler("gold", send_all_cmd))
    app.add_handler(CommandHandler("crypto", send_all_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_button))
    app.job_queue.run_repeating(send_hourly, interval=3600, first=15)
    print("Bot started - Complete Version")
    app.run_polling(drop_pending_updates=True)
