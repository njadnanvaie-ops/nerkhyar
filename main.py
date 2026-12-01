import os
import requests
import threading
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN", "")
print("TOKEN exists:", bool(TOKEN))

# برای روشن نگه داشتن Render
app_web = Flask(__name__)
@app_web.route('/')
def home():
    return "Bot is alive!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app_web.run(host="0.0.0.0", port=port)

ITEMS = {
    "dollar": ("💵 دلار آمریکا", "دلار", "currency"),
    "euro": ("💶 یورو", "یورو", "currency"),
    "lira": ("🇹🇷 لیر ترکیه", "لیر ترکیه", "currency"),
    "dirham": ("🇦🇪 درهم امارات", "درهم امارات", "currency"),
    "dinar_iraq": ("🇮🇶 دینار عراق", "دینار عراق", "currency"),
    "riyal_saudi": ("🇸🇦 ریال عربستان", "ریال عربستان", "currency"),
    "afghani": ("🇦🇫 افغانی افغانستان", "افغانی", "currency"),
    "manat_aze": ("🇦🇿 منات آذربایجان", "منات آذربایجان", "currency"),
    "dram": ("🇦🇲 درام ارمنستان", "درام ارمنستان", "currency"),
    "rupee_pak": ("🇵🇰 روپیه پاکستان", "روپیه پاکستان", "currency"),
    "manat_turk": ("🇹🇲 منات ترکمنستان", "منات ترکمنستان", "currency"),
    "ruble": ("🇷🇺 روبل روسیه", "روبل روسیه", "currency"),
    "gold18": ("🪙 طلای 18 عیار", "طلای 18 عیار", "currency"),
    "silver": ("🥈 نقره", "نقره", "currency"),
    "seke": ("🪙 سکه تمام", "سکه تمام بهار", "currency"),
    "nim": ("🪙 نیم سکه", "نیم سکه", "currency"),
    "rob": ("🪙 ربع سکه", "ربع سکه", "currency"),
    "gerami": ("🪙 سکه گرمی", "سکه گرمی", "currency"),
    "bitcoin": ("₿ بیت‌کوین", "bitcoin", "crypto"),
    "kaspa": ("🪙 کاسپا", "kaspa", "crypto"),
    "tether": ("💲 تتر", "تتر", "currency"),
}

_cache = {"currency": None, "crypto": {}}

CURRENCY_SOURCES = [
    "https://brsapi.ir/FreeTsetmcBourseApi/Api_Free_Gold_Currency.json",
    "https://nerkh.jahankhahan.shop/data/live.json",
]

def _normalize(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # فرمت سایت دوم رو به فرمت سایت اول تبدیل میکنیم
        out = []
        items = data.get("rates") or data.get("data") or data
        if isinstance(items, dict):
            for k, v in items.items():
                price = v.get("price") if isinstance(v, dict) else v
                if price:
                    out.append({"name": k, "price": price})
        return out
    return []

def get_currency_list():
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in CURRENCY_SOURCES:
        try:
            r = requests.get(url, headers=headers, timeout=10)
            if r.status_code != 200:
                continue
            data = _normalize(r.json())
            if data:
                _cache["currency"] = data
                return data
        except Exception as e:
            print(f"Failed {url}: {e}")
            continue
    return _cache["currency"] or []

def get_crypto_prices():
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd"
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            _cache["crypto"] = r.json()
            return _cache["crypto"]
    except Exception as e:
        print(f"CoinGecko failed: {e}")
    try:
        result = {}
        for symbol, cid in [("BTCUSDT", "bitcoin"), ("KASUSDT", "kaspa")]:
            r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}", headers=headers, timeout=15)
            if r.status_code == 200:
                result[cid] = {"usd": float(r.json().get("price", 0))}
        if result:
            _cache["crypto"] = result
            return result
    except Exception as e:
        print(f"Binance failed: {e}")
    return _cache["crypto"]

def find_currency_price(keyword):
    items = get_currency_list()
    for it in items:
        name = str(it.get("name", ""))
        if keyword in name:
            try:
                return int(float(str(it.get("price", 0)).replace(",", "")))
            except:
                pass
    return None

def find_price(key):
    label, keyword, typ = ITEMS[key]
    if typ == "currency":
        return find_currency_price(keyword)
    if typ == "crypto":
        cryptos = get_crypto_prices()
        usd_price = cryptos.get(keyword, {}).get("usd")
        if usd_price is None:
            return None
        dollar = find_currency_price("دلار")
        if dollar:
            return int(float(usd_price) * dollar)
        return usd_price
    return None

def format_price(p):
    if p is None:
        return "در دسترس نیست ❌"
    return f"{p:,} تومان"

def main_menu():
    keyboard = []
    row = []
    for key, (label, _, _) in ITEMS.items():
        row.append(InlineKeyboardButton(label, callback_data=key))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append([InlineKeyboardButton("🔄 بروزرسانی همه", callback_data="all")])
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! 👋\nقیمت لحظه‌ای رو انتخاب کن:", reply_markup=main_menu())

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    key = query.data
    if key == "all":
        text = "📊 *قیمت‌های لحظه‌ای:*\n\n"
        for k, (label, _, _) in ITEMS.items():
            p = find_price(k)
            text += f"{label}: {format_price(p)}\n"
        try:
            await query.edit_message_text(text, reply_markup=main_menu(), parse_mode="Markdown")
        except:
            pass
        return
    if key in ITEMS:
        label, _, _ = ITEMS[key]
        p = find_price(key)
        text = f"{label}\n\n💰 قیمت: *{format_price(p)}*"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 برگشت", callback_data="back")],
            [InlineKeyboardButton("🔄 بروزرسانی همه", callback_data="all")]
        ])
        try:
            await query.edit_message_text(text, reply_markup=kb, parse_mode="Markdown")
        except:
            pass
        return
    if key == "back":
        try:
            await query.edit_message_text("سلام! 👋\nقیمت لحظه‌ای رو انتخاب کن:", reply_markup=main_menu())
        except:
            pass


if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    if not TOKEN:
        print("ERROR: BOT_TOKEN is empty! Web only mode")
        import time
        while True:
            time.sleep(3600)
    else:
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CallbackQueryHandler(button))
        print("Bot is running...")
        app.run_polling()
