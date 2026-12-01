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
    # طلا و سکه
    j = get_json("https://api.navasan.tech/latest/?api_key=free")
    try:
        if j:
            if "geram18" in j: data["gold18"] = float(j["geram18"]["value"])
            if "sekke_emami" in j: data["sekke_emami"] = float(j["sekke_emami"]["value"])
    except: pass
    # بیتکوین و کاسپا
    j = get_json("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd")
    try:
        if j:
            if "bitcoin" in j: data["btc_usd"] = float(j["bitcoin"]["usd"])
            if "kaspa" in j: data["kas_usd"] = float(j["kaspa"]["usd"])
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
    if q.data == "tether":
        txt = f"💵 تتر: {fmt(data.get('tether'))} تومان\n💵 دلار: {fmt(data.get('dollar'))} تومان" if "tether" in data else "❌ فعلا در دسترس نیست"
    elif q.data == "gold":
        txt = f"🥇 طلا ۱۸ عیار: {fmt(data.get('gold18'))} تومان\n🪙 سکه امامی: {fmt(data.get('sekke_emami'))} تومان" if "gold18" in data else "❌ فعلا در دسترس نیست"
    elif q.data == "crypto":
        txt = f"₿ بیت‌کوین: {fmt(data.get('btc_toman'))} تومان\n⚡ کاسپا: {fmt(data.get('kas_toman'))} تومان" if "btc_usd" in data else "❌ فعلا در دسترس نیست"
    elif q.data == "neighbors":
        txt = f"🇦🇫 افغانی: {fmt(data.get('afn'))}\n🇵🇰 پاکستان: {fmt(data.get('pkr'))}\n🇹🇷 لیر: {fmt(data.get('try'))}\n🇮🇶 دینار عراق: {fmt(data.get('iqd'))}\n🇦🇿 منات آذربایجان: {fmt(data.get('azn'))}\n🇦🇲 درام: {fmt(data.get('amd'))}\n🇹🇲 منات ترکمنستان: {fmt(data.get('tmt'))}\n🇦🇪 درهم: {fmt(data.get('aed'))}\n🇸🇦 ریال سعودی: {fmt(data.get('sar'))}\n🇶🇦 ریال قطر: {fmt(data.get('qar'))}\n🇰🇼 دینار کویت: {fmt(data.get('kwd'))}\n🇧🇭 دینار بحرین: {fmt(data.get('bhd'))}\n🇴🇲 ریال عمان: {fmt(data.get('omr'))}" if "afn" in data else "❌ فعلا در دسترس نیست"
    elif q.data == "refresh":
        await q.edit_message_text("🔄 بروز شد", reply_markup=main_menu()); return
    else: txt = "انتخاب کن:"
    await q.edit_message_text(txt, reply_markup=main_menu())

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.run_polling()
