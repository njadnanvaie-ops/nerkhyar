import os, threading, time, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN")
CACHE = {"time": 0, "data": {}}
HEADERS = {"User-Agent": "Mozilla/5.0"}

def run_dummy_server():
    try:
        port = int(os.environ.get("PORT", 10000))
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
            def log_message(self, *a): pass
        HTTPServer(("0.0.0.0", port), H).serve_forever()
    except: pass
threading.Thread(target=run_dummy_server, daemon=True).start()

def get_json(url, timeout=10):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except: pass
    return None

def parse_price(v):
    try:
        return float(str(v).replace(",", "").replace("٬", "").strip())
    except:
        return None

def fetch_prices(force=False):
    if not force and time.time() - CACHE["time"] < 30 and CACHE["data"]:
        return CACHE["data"]
    data = {}
    # تتر - نوبیتکس
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/USDTIRT")
    try:
        if j:
            data["tether"] = float(j["lastTradePrice"])
            data["dollar"] = data["tether"]
    except: pass
    # طلا و سکه - اونس جهانی
    ounce = None
    # منبع 1: gold-api
    j = get_json("https://api.gold-api.com/price/XAU")
    try:
        if j:
            ounce = parse_price(j.get("price"))
    except: pass
    # منبع 2: goldprice.org - فیلد درستش xauPrice هست
    if not ounce:
        j = get_json("https://data-asg.goldprice.org/dbXRates/USD.json")
        try:
            if j and "items" in j and len(j["items"]) > 0:
                item = j["items"][0]
                ounce = parse_price(item.get("xauPrice")) or parse_price(item.get("currUSD")) or parse_price(item.get("xau"))
        except: pass
    # منبع 3: کوین‌گکو - PAX Gold = همون اونس
    if not ounce:
        j = get_json("https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd")
        try:
            if j and "pax-gold" in j:
                ounce = parse_price(j["pax-gold"].get("usd"))
        except: pass
    # منبع 4: کوین‌گکو - Tether Gold
    if not ounce:
        j = get_json("https://api.coingecko.com/api/v3/simple/price?ids=tether-gold&vs_currencies=usd")
        try:
            if j and "tether-gold" in j:
                ounce = parse_price(j["tether-gold"].get("usd"))
        except: pass
    try:
        if ounce and "tether" in data:
            gold18 = ounce * data["tether"] / 31.1034768 * 0.75
            data["gold18"] = gold18
            data["sekke_emami"] = gold18 * 10.35
    except: pass
    # بیت‌کوین - نوبیتکس
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/BTCIRT")
    try:
        if j:
            data["btc_toman"] = float(j["lastTradePrice"])
    except: pass
    # کاسپا - نوبیتکس
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/KASIRT")
    try:
        if j and j.get("lastTradePrice"):
            data["kas_toman"] = float(j["lastTradePrice"])
            if "tether" in data and data["tether"]:
                data["kas_usd"] = data["kas_toman"] / data["tether"]
    except: pass
    # کاسپا - CoinPaprika
    if "kas_usd" not in data:
        j = get_json("https://api.coinpaprika.com/v1/tickers/kas-kaspa")
        try:
            if j:
                p = parse_price(j.get("quotes", {}).get("USD", {}).get("price"))
                if p:
                    data["kas_usd"] = p
        except: pass
    # کاسپا - CoinGecko
    if "kas_usd" not in data:
        j = get_json("https://api.coingecko.com/api/v3/simple/price?ids=kaspa&vs_currencies=usd")
        try:
            if j and "kaspa" in j:
                data["kas_usd"] = float(j["kaspa"]["usd"])
        except: pass
    if "tether" in data:
        if "btc_toman" in data:
            try:
                data["btc_usd"] = data["btc_toman"] / data["tether"]
            except: pass
        if "kas_usd" in data and "kas_toman" not in data:
            try:
                data["kas_toman"] = data["kas_usd"] * data["tether"]
            except: pass
    # همسایه‌ها
    j = get_json("https://open.er-api.com/v6/latest/USD")
    try:
        if j and "rates" in j and "tether" in data:
            r = j["rates"]
            t = data["tether"]
            pairs = {"afn":"AFN","pkr":"PKR","try":"TRY","iqd":"IQD","azn":"AZN","amd":"AMD","tmt":"TMT","aed":"AED","sar":"SAR","qar":"QAR","kwd":"KWD","bhd":"BHD","omr":"OMR"}
            for key, code in pairs.items():
                if code in r:
                    data[key] = t / float(r[code])
    except: pass
    if data:
        CACHE["time"] = time.time()
        CACHE["data"] = data
    return data

def fmt(n):
    try:
        return f"{int(float(n)):,}"
    except:
        return "نامشخص"

def main_menu():
    kb = [
        [InlineKeyboardButton("💵 تتر | دلار", callback_data="tether")],
        [InlineKeyboardButton("🥇 طلا | 🪙 سکه", callback_data="gold")],
        [InlineKeyboardButton("₿ بیت‌کوین | کاسپا", callback_data="crypto
