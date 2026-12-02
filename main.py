import os, requests
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ.get("BOT_TOKEN")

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

def get_crypto():
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa,tether&vs_currencies=usd", timeout=15)
        d = r.json()
        return {"bitcoin": d.get("bitcoin", {}).get("usd", 0), "kaspa": d.get("kaspa", {}).get("usd", 0), "tether": d.get("tether", {}).get("usd", 0)}
    except:
        return {"bitcoin": 0, "kaspa": 0, "tether": 0}

def get_prices():
    try:
        r = requests.get("https://api.tgju.org/v1/market/indicator/summary-table-data/currency", timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        data = r.json()
        items = data.get("data", []) if isinstance(data, dict) else data
        mp = {}
        for it in items:
            title = str(it.get("title", "")).strip()
            price = it.get("p") or it.get("price") or 0
            if isinstance(price, str):
                price = int(price.replace(",", "").strip() or 0)
            mp[title] = price
        def find(*keys):
            for k in keys:
                for t, v in mp.items():
                    if k in t:
                        return v
            return 0
        return {
            "dollar": find("دلار"),
            "tether": 0, # از کریپتو میاد
            "euro": find("یورو"),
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
            "tala": find("طلای 18 عیار", "گرم طلا"),
            "silver": find("نقره"),
            "sekkeh": find("سکه امامی"),
            "bahar": find("بهار آزادی"),
            "nim": find("نیم سکه"),
            "rob": find("ربع سکه"),
            "gram": find("سکه گرمی"),
        }
    except Exception as e:
        print("TGJU error:", e)
        return None

KEYBOARD = [
    ["💵 دلار آمریکا", "💶 یورو"],
    ["🇹🇷 لیر ترکیه", "🇦🇪 درهم امارات"],
    ["🇮🇶 دینار عراق", "🇸🇦 ریال عربستان"],
    ["🇦🇫 افغانی افغانستان", "🇦🇿 منات آذربایجان"],
    ["🇦🇲 درام ارمنستان", "🇵🇰 روپیه پاکستان"],
    ["🇹🇲 منات ترکمنستان", "🇷🇺 روبل روسیه"],
    ["✨ طلای 18 عیار", "🥈 نقره"],
    ["🪙 سکه تمام", "🪙 نیم سکه"],
    ["🪙 ربع سکه", "🪙 سکه گرمی"],
    ["₿ بیت کوین", "🟣 کاسپا"],
    ["💲 تتر", "🪙 سکه امامی"],
]

def f(v):
    try: return f"{int(float(v)):,}"
    except: return str(v)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    markup = ReplyKeyboardMarkup(KEYBOARD, resize_keyboard=True)
    await update.message.reply_text("قیمت لحظه‌ای رو انتخاب کن:", reply_markup=markup)
    # بعدش لیست کامل رو هم میفرستیم
    await send_all(update)

async def send_all(update: Update):
    p = get_prices()
    c = get_crypto()
    if not p:
        await update.message.reply_text("سعی مجدد - سرور شلوغه، دوباره /start بزن")
        return
    msg = f"""💵 دلار آمریکا: {f(p['dollar'])}
💲 تتر: ${c['tether']}
💶 یورو: {f(p['euro'])}
🇦🇪 درهم امارات: {f(p['derham'])}
🇹🇷 لیر ترکیه: {f(p['lira'])}
🇮🇶 دینار عراق: {f(p['dinar_iraq'])}
🇸🇦 ریال عربستان: {f(p['riyal_saudi'])}
🇦🇫 افغانی افغانستان: {f(p['afghani'])}
🇦🇿 منات آذربایجان: {f(p['manat'])}
🇦🇲 درام ارمنستان: {f(p['dram'])}
🇵🇰 روپیه پاکستان: {f(p['rupee_pak'])}
🇹🇲 منات ترکمنستان: {f(p['manat_turk'])}
🇷🇺 روبل روسیه: {f(p['ruble'])}

✨ طلای 18 عیار: {f(p['tala'])}
🥈 نقره: {f(p['silver'])}
🪙 سکه امامی: {f(p['sekkeh'])}
🪙 سکه بهار: {f(p['bahar'])}
🪙 نیم سکه: {f(p['nim'])}
🪙 ربع سکه: {f(p['rob'])}
🪙 سکه گرمی: {f(p['gram'])}

₿ بیت کوین: ${f(c['bitcoin'])}
🟣 کاسپا: ${c['kaspa']}
"""
    await update.message.reply_text(msg)

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = update.message.text or ""
    p = get_prices()
    c = get_crypto()
    if not p:
        await update.message.reply_text("سرور شلوغه، دوباره بزن")
        return
    mapping = {
        "دلار": f"💵 دلار آمریکا: {f(p['dollar'])} تومان",
        "تتر": f"💲 تتر: ${c['tether']}",
        "یورو": f"💶 یورو: {f(p['euro'])} تومان",
        "درهم": f"🇦🇪 درهم امارات: {f(p['derham'])} تومان",
        "لیر": f"🇹🇷 لیر ترکیه: {f(p['lira'])} تومان",
        "دینار": f"🇮🇶 دینار عراق: {f(p['dinar_iraq'])} تومان",
        "ریال": f"🇸🇦 ریال عربستان: {f(p['riyal_saudi'])} تومان",
        "افغانی": f"🇦🇫 افغانی: {f(p['afghani'])} تومان",
        "آذربایجان": f"🇦🇿 منات آذربایجان: {f(p['manat'])} تومان",
        "درام": f"🇦🇲 درام: {f(p['dram'])} تومان",
        "روپیه": f"🇵🇰 روپیه پاکستان: {f(p['rupee_pak'])} تومان",
        "ترکمنستان": f"🇹🇲 منات ترکمنستان: {f(p['manat_turk'])} تومان",
        "روبل": f"🇷🇺 روبل: {f(p['ruble'])} تومان",
        "طلای 18": f"✨ طلای 18 عیار: {f(p['tala'])} تومان",
        "نقره": f"🥈 نقره: {f(p['silver'])} تومان",
        "سکه تمام": f"🪙 سکه تمام: {f(p['sekkeh'])} تومان",
        "سکه امامی": f"🪙 سکه امامی: {f(p['sekkeh'])} تومان",
        "نیم سکه": f"🪙 نیم سکه: {f(p['nim'])} تومان",
        "ربع سکه": f"🪙 ربع سکه: {f(p['rob'])} تومان",
        "گرمی": f"🪙 سکه گرمی: {f(p['gram'])} تومان",
        "بیت کوین": f"₿ بیت کوین: ${f(c['bitcoin'])}",
        "کاسپا": f"🟣 کاسپا: ${c['kaspa']}",
    }
    for k, v in mapping.items():
        if k in txt:
            await update.message.reply_text(v)
            return
    await send_all(update)

if __name__ == "__main__":
    keep_alive()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_button))
    print("Bot started...")
    app.run_polling()
