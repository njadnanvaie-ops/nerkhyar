import os, threading, time, requests
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN") or os.environ.get("TELEGRAM_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")

# ===== 1. پورت الکی برای سبز شدن رندر =====
def run_dummy_server():
    try:
        port = int(os.environ.get("PORT", 10000))
        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
            def log_message(self, *a): pass
        HTTPServer(("0.0.0.0", port), H).serve_forever()
    except Exception as e:
        print("dummy server error:", e)

threading.Thread(target=run_dummy_server, daemon=True).start()

# ===== 2. گرفتن قیمت با چند منبع - مخصوص ایران =====
CACHE = {"time": 0, "data": {}}
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_json(url, timeout=8):
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except Exception as e:
        print("fetch fail", url, e)
    return None

def fetch_prices():
    # اگه کمتر از 30 ثانیه گذشته، از کش استفاده کن
    if time.time() - CACHE["time"] < 30 and CACHE["data"]:
        return CACHE["data"]
    
    data = {}
    
    # --- تتر و دلار از نوبیتکس (پایدارترین برای ایران) ---
    j = get_json("https://apiv2.nobitex.ir/v3/orderbook/USDTIRT")
    try:
        if j:
            data["tether"] = float(j["lastTradePrice"])
            data["dollar"] = data["tether"]  # تتر = دلار بازار آزاد
    except: pass

    # --- بک‌آپ تتر از تترلند ---
    if "tether" not in data:
        j = get_json("https://api.tetherland.com/currencies")
        try:
            if j:
                for k, v in j.get("data", {}).get("currencies", {}).items():
                    if k == "USDT":
                        data["tether"] = float(v["price"])
        except: pass

    # --- بک‌آپ دلار از بن‌بست ---
    if "dollar" not in data:
        j = get_json("https://api.bonbast.com/v2/")
        try:
            if j:
                data["dollar"] = float(str(j["usd1"]).replace(",", ""))
        except: pass

    # --- طلا و سکه از TGJU ---
    j = get_json("https://api.tgju.org/v1/market/indicator/summary-table-data/sterling", timeout=10)
    try:
        if j and "data" in j:
            # این API ساختارش عوض میشه، پس با احتیاط میخونیم
            pass
    except: pass

    # --- طلا و سکه از منبع دوم ---
    j = get_json("https://api.navasan.tech/latest/?api_key=free", timeout=8)
    try:
        if j:
            if "sekke" in j: data["sekke"] = float(j["sekke"]["value"])
            if "sekke_emami" in j: data["sekke_emami"] = float(j["sekke_emami"]["value"])
            if "geram18" in j: data["gold18"] = float(j["geram18"]["value"])
            if "usd" in j and "dollar" not in data: data["dollar"] = float(j["usd"]["value"])
    except: pass

    if data:
        CACHE["time"] = time.time()
        CACHE["data"] = data
    return data

def fmt(n):
    try: return f"{int(float(n)):,}"
    except: return "نامشخص"

def main_menu():
    kb = [
        [InlineKeyboardButton("💵 تتر | دلار", callback_data="tether")],
        [InlineKeyboardButton("🥇 طلا ۱۸ عیار", callback_data="gold")],
        [InlineKeyboardButton("🪙 سکه امامی", callback_data="sekke")],
        [InlineKeyboardButton("🔄 بروزرسانی", callback_data="refresh")],
    ]
    return InlineKeyboardMarkup(kb)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام 👋\nبه ربات نرخ‌یار خوش اومدی\nیکی رو انتخاب کن:",
        reply_markup=main_menu()
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = fetch_prices()
    
    if q.data == "tether":
        if "tether" in data:
            txt = f"💵 **تتر:** {fmt(data['tether'])} تومان\n💵 **دلار آزاد:** {fmt(data.get('dollar', data['tether']))} تومان"
        else:
            txt = "❌ قیمت فعلاً در دسترس نیست، 1 دقیقه دیگه دوباره بزن\n(منبع قیمت قطع شده)"
    elif q.data == "gold":
        if "gold18" in data:
            txt = f"🥇 **طلا ۱۸ عیار:** {fmt(data['gold18'])} تومان"
        else:
            txt = "❌ قیمت طلا فعلاً در دسترس نیست"
    elif q.data == "sekke":
        if "sekke_emami" in data:
            txt = f"🪙 **سکه امامی:** {fmt(data['sekke_emami'])} تومان"
        else:
            txt = "❌ قیمت سکه فعلاً در دسترس نیست"
    elif q.data == "refresh":
        txt = "🔄 بروز شد، یکی رو انتخاب کن"
        await q.edit_message_text(txt, reply_markup=main_menu())
        return
    else:
        txt = "انتخاب کن:"
    
    await q.edit_message_text(txt, reply_markup=main_menu(), parse_mode="Markdown")

if __name__ == "__main__":
    print("Bot starting...")
    if not TOKEN:
        print("ERROR: BOT_TOKEN not set!")
    else:
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CallbackQueryHandler(button))
        print("Bot started - polling...")
        app.run_polling()
