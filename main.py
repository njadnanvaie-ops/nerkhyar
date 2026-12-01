import os
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN", "")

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

_cache = {"currency": None, "crypto": {}, "dollar": None}

# ========== سرورهای پول و طلا - به ترتیب امتحان میشه ==========
CURRENCY_SOURCES = [
    "https://brsapi.ir/FreeTsetmcBourseApi/Api_Free_Gold_Currency.json",
    "https://api.tgju.org/v1/market/indicator/summary-table-data/price_dollar_rl",
    "https://www.tgju.org/json",
]

def get_currency_list():
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in CURRENCY_SOURCES:
        try:
            print(f"Trying currency source: {url}")
            r = requests.get(url, headers=headers, timeout=12)
            if r.status_code != 200:
                continue
            data = r.json()
            # اگه لیست بود - مثل brsapi
            if isinstance(data, list) and len(data) > 0:
                _cache["currency"] = data
                print(f"OK from {url}")
                return data
            # اگه دیکشنری tgju بود
            if isinstance(data, dict):
                # tgju ساختار فرق میکنه، فعلا رد میکنیم و میریم سرور بعدی
                # چون brsapi کاملتره
                continue
        except Exception as e:
            print(f"Failed {url}: {e}")
            continue
    print("All currency sources failed, using cache")
    return _cache["currency"] or []

# ========== سرورهای کریپتو - به ترتیب امتحان میشه ==========
def get_crypto_prices():
    headers = {"User-Agent": "Mozilla/5.0"}
    # سرور 1: CoinGecko
    try:
        url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd"
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code == 200:
            _cache["crypto"] = r.json()
            print("Crypto OK from CoinGecko")
            return _cache["crypto"]
    except Exception as e:
        print(f"CoinGecko failed: {e}")

    # سرور 2: Binance - اگه CoinGecko خراب شد
    try:
        result = {}
        for symbol, cid in [("BTCUSDT", "bitcoin"), ("KASUSDT", "kaspa")]:
            r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}", headers=headers, timeout=12)
            if r.status_code == 200:
                result[cid] = {"usd": float(r.json().get("price", 0))}
        if result:
            _cache["crypto"] = result
            print("Crypto OK from Binance")
            return result
    except Exception as e:
        print(f"Binance failed: {e}")

    # سرور 3: CoinPaprika
    try:
        result = {}
        for cid, paprika_id in [("bitcoin", "btc-bitcoin"), ("kaspa", "kas-kaspa")]:
            r = requests.get(f"https://api.coinpaprika.com/v1/tickers/{paprika_id}", headers=headers, timeout=12)
            if r.status_code == 200:
                result[cid] = {"usd": float(r.json()["quotes"]["USD"]["price"])}
        if result:
            _cache["crypto"] = result
            print("Crypto OK from CoinPaprika")
            return result
    except Exception as e:
        print(f"CoinPaprika failed: {e}")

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
    for it in items:
        name = str(it.get("name", ""))
        if keyword.split()[0] in name:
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
        await query.edit_message_text(text, reply_markup=main_menu(), parse_mode="Markdown")
        return

    if key in ITEMS:
        label, _, _ = ITEMS[key]
        p = find_price(key)
        text = f"{label}\n\n💰 قیمت: *{format_price(p)}*"
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 برگشت", callback_data="back")],
            [InlineKeyboardButton("🔄 بروزرسانی همه", callback_data="all")]
        ])
        await query.edit_message_text(text, reply_markup=kb, parse_mode="Markdown")
        return

    if key == "back":
        await query.edit_message_text("سلام! 👋\nقیمت لحظه‌ای رو انتخاب کن:", reply_markup=main_menu())

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    print("Bot is running...")
    app.run_polling()
