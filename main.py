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

def get_json(url, timeout=8):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code == 200: return r.json()
    except: pass
    return None

def fetch_prices():
    if time.time() - CACHE["time"] < 30 and CACHE["data"]: return CACHE["data"]
    data = {}
    # تتر
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/USDTIRT")
    try:
        if j: data["tether"] = float(j["lastTradePrice"]); data["dollar"] = data["tether"]
    except: pass

    # طلا و سکه - TGJU + Bonbast
    j = get_json("https://www.tgju.org/json")
    try:
        if j:
            if "geram18" in j: data["gold18"] = float(str(j["geram18"]["p"]).replace(",", ""))
            if "sekke_emami" in j: data["sekke_emami"] = float(str(j["sekke_emami"]["p"]).replace(",", ""))
    except: pass
    if "gold18" not in data:
        j = get_json("https://api.bonbast.com/v2/")
        try:
            if j:
                if "gold18" in j: data["gold18"] = float(str(j["gold18"]).replace(",", ""))
                if "coin_emami" in j: data["sekke_emami"] = float(str(j["coin_emami"]).replace(",", ""))
        except: pass

    # بیتکوین و کاسپا - بایننس
    j = get_json('https://api.binance.com/api/v3/ticker/price?symbols=["BTCUSDT","KASUSDT"]')
    try:
        if j:
            for item in j:
                if item["symbol"] == "BTCUSDT": data["btc_usd"] = float(item["price"])
                if item["symbol"] == "KASUSDT": data["kas_usd"] = float(item["price"])
            if "tether" in data:
                if "btc_usd" in data: data["btc_toman"] = data["btc_usd"] * data["tether"]
                if "kas_usd" in data: data["kas_toman"] = data["kas_usd"] * data["tether"]
    except: pass

    # همسایه‌ها
    j = get_json("https://open.er-api.com/v6/latest/USD")
    try:
        if j and "rates" in j and "tether" in data:
            r, t = j["rates"], data["tether"]
            for key, code in {"afn":"AFN","pkr":"PKR","try":"TRY","iqd":"IQD","azn":"AZN","amd":"AMD","tmt":"TMT","aed":"AED","sar":"SAR","qar":"QAR","kwd":"KWD","bhd":"BHD","omr":"OMR"}.items():
                if code in r: data[key] = t / float(r[code])
    except: pass

    if data: CACHE["time"] = time.time(); CACHE["data"] = data
    return data

def fmt(n):
    try: return f"{int(float(n)):,}"
    except: return "نامشخص"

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
    q = update.callback_query; await q.answer(); data = fetch_prices()
    txt = ""
    if q.data == "tether":
        txt = f"💵 تتر: {fmt(data.get('tether'))} تومان\n💲 دلار: {fmt(data.get('dollar'))} تومان"
    elif q.data == "gold":
        txt = f"🥇 طلای ۱۸ عیار: {fmt(data.get('gold18'))} تومان\n🪙 سکه امامی: {fmt(data.get('sekke_emami'))} تومان"
    elif q.data == "crypto":
        txt = f"₿ بیت‌کوین: {fmt(data.get('btc_toman'))} تومان\n💲 قیمت دلاری: {fmt(data.get('btc_usd'))} $\n\n🔷 کاسپا: {fmt(data.get('kas_toman'))} تومان\n💲 قیمت دلاری: {data.get('kas_usd', 'نامشخص')} $"
    elif q.data == "neighbors":
        txt = "🌍 پول همسایه‌ها (به تومان):\n"
        names = {"afn":"🇦🇫 افغانی","pkr":"🇵🇰 روپیه پاکستان","try":"🇹🇷 لیر ترکیه","iqd":"🇮🇶 دینار عراق","azn":"🇦🇿 منات آذربایجان","amd":"🇦🇲 درام ارمنستان","tmt":"🇹🇲 منات ترکمنستان","aed":"🇦🇪 درهم امارات","sar":"🇸🇦 ریال عربستان","qar":"🇶🇦 ریال قطر","kwd":"🇰🇼 دینار کویت","bhd":"🇧🇭 دینار بحرین","omr":"🇴🇲 ریال عمان"}
        for k, name in names.items():
            if k in data: txt += f"{name}: {fmt(data[k])}\n"
    elif q.data == "refresh":
        txt = "✅ بروز شد، یکی رو انتخاب کن:"
    await q.edit_message_text(txt, reply_markup=main_menu())

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    print("Bot started...")
    app.run_polling()
    
