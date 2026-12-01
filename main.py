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
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/USDTIRT")
    try:
        if j:
            data["tether"] = float(j["lastTradePrice"])
            data["dollar"] = data["tether"]
    except: pass
    for sym, key in [("geram18", "gold18"), ("sekee", "sekke_emami")]:
        j = get_json(f"https://api.tgju.org/v1/market/indicator/summary-table-data/{sym}")
        try:
            if j:
                d = j.get("data") if isinstance(j, dict) else None
                if isinstance(d, dict) and "p" in d:
                    p = parse_price(d["p"])
                    if p:
                        data[key] = p / 10
                if isinstance(d, list) and len(d) > 0 and "p" in d[0]:
                    p = parse_price(d[0]["p"])
                    if p:
                        data[key] = p / 10
        except: pass
    if "gold18" not in data or "sekke_emami" not in data:
        j = get_json("https://www.tgju.org/json")
        try:
            if j:
                if "gold18" not in data and "geram18" in j:
                    p = parse_price(j["geram18"].get("p"))
                    if p:
                        data["gold18"] = p / 10 if p > 10000000 else p
                if "sekke_emami" not in data:
                    for k in ["sekke_emami", "sekee", "sekke"]:
                        if k in j and isinstance(j[k], dict):
                            p = parse_price(j[k].get("p"))
                            if p:
                                data["sekke_emami"] = p / 10 if p > 100000000 else p
                                break
        except: pass
    if "gold18" not in data or "sekke_emami" not in data:
        j = get_json("https://api.bonbast.com/v2/")
        try:
            if j:
                if "gold18" not in data and "gold18" in j:
                    p = parse_price(j["gold18"])
                    if p:
                        data["gold18"] = p
                if "sekke_emami" not in data and "coin_emami" in j:
                    p = parse_price(j["coin_emami"])
                    if p:
                        data["sekke_emami"] = p
        except: pass
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/BTCIRT")
    try:
        if j:
            data["btc_toman"] = float(j["lastTradePrice"])
    except: pass
    j = get_json("https://api.coinex.com/v1/market/ticker?market=KASUSDT")
    try:
        if j and isinstance(j, dict) and "data" in j:
            t = j["data"].get("ticker", {})
            p = parse_price(t.get("last"))
            if p:
                data["kas_usd"] = p
    except: pass
    if "tether" in data:
        if "btc_toman" in data:
            try:
                data["btc_usd"] = data["btc_toman"] / data["tether"]
            except: pass
        if "kas_usd" in data:
            try:
                data["kas_toman"] = data["kas_usd"] * data["tether"]
            except: pass
    if "btc_toman" not in data or "kas_toman" not in data:
        j = get_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd")
        try:
            if j:
                if "bitcoin" in j:
                    data["btc_usd"] = float(j["bitcoin"]["usd"])
                if "kaspa" in j:
                    data["kas_usd"] = float(j["kaspa"]["usd"])
                if "tether" in data:
                    if "btc_usd" in data and "btc_toman" not in data:
                        data["btc_toman"] = data["btc_usd"] * data["tether"]
                    if "kas_usd" in data and "kas_toman" not in data:
                        data["kas_toman"] = data["kas_usd"] * data["tether"]
        except: pass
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
        [InlineKeyboardButton("₿ بیت‌کوین | کاسپا", callback_data="crypto")],
        [InlineKeyboardButton("🌍 پول همسایه‌ها", callback_data="neighbors")],
        [InlineKeyboardButton("🔄 بروزرسانی", callback_data="refresh")],
    ]
    return InlineKeyboardMarkup(kb)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام 👋\nیکی رو انتخاب کن:", reply_markup=main_menu())

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "refresh":
        data = fetch_prices(force=True)
        await q.edit_message_text("✅ بروز شد، یکی رو انتخاب کن:", reply_markup=main_menu())
        return
    data = fetch_prices()
    txt = "خطا"
    if q.data == "tether":
        txt = f"💵 تتر: {fmt(data.get('tether'))} تومان\n💲 دلار: {fmt(data.get('dollar'))} تومان"
    if q.data == "gold":
        txt = f"🥇 طلای ۱۸ عیار: {fmt(data.get('gold18'))} تومان\n🪙 سکه امامی: {fmt(data.get('sekke_emami'))} تومان"
    if q.data == "crypto":
        txt = f"₿ بیت‌کوین: {fmt(data.get('btc_toman'))} تومان\n💲 قیمت دلاری: {fmt(data.get('btc_usd'))} $\n\n🔷 کاسپا: {fmt(data.get('kas_toman'))} تومان\n💲 قیمت دلاری: {fmt(data.get('kas_usd'))} $"
    if q.data == "neighbors":
        txt = "🌍 پول همسایه‌ها (به تومان):\n"
        names = {"afn":"🇦🇫 افغانی","pkr":"🇵🇰 روپیه پاکستان","try":"🇹🇷 لیر ترکیه","iqd":"🇮🇶 دینار عراق","azn":"🇦🇿 منات آذربایجان","amd":"🇦🇲 درام ارمنستان","tmt":"🇹🇲 منات ترکمنستان","aed":"🇦🇪 درهم امارات","sar":"🇸🇦 ریال عربستان","qar":"🇶🇦 ریال قطر","kwd":"🇰🇼 دینار کویت","bhd":"🇧🇭 دینار بحرین","omr":"🇴🇲 ریال عمان"}
        for k, name in names.items():
            if k in data:
                txt += f"{name}: {fmt(data[k])}\n"
    await q.edit_message_text(txt, reply_markup=main_menu())

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    print("Bot started...")
    app.run_polling()
