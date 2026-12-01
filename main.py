import os, re, requests
from flask import Flask
import threading
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "Bot is alive!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host='0.0.0.0', port=port)

HEADERS = {"User-Agent": "Mozilla/5.0"}

def clean_num(s):
    if not s: return None
    s = str(s).replace("٬","").replace(",","").replace("تومان","").strip()
    m = re.search(r"(\d+)", s)
    if not m: return None
    v = int(m.group(1))
    return v if v > 100 else None

# --- منبع 1: TGJU ajax ---
def source_tgju_ajax():
    try:
        r = requests.get("https://call1.tgju.org/ajax.json", headers=HEADERS, timeout=15)
        cur = r.json().get("current", {})
        def g(k):
            try: return int(str(cur[k]["p"]).replace(",","")) // 10
            except: return None
        return {
            "دلار 🇺🇸": g("price_dollar_rl"),
            "یورو 🇪🇺": g("price_eur"),
            "طلا 18 عیار 🥇": g("geram18"),
            "سکه امامی 🪙": g("sekee"),
            "بیت‌کوین ₿": g("crypto-bitcoin"),
            "تتر 💵": g("crypto-tether"),
            "🇮🇶 دینار عراق": g("price_iqd"),
            "🇦🇫 افغانی افغانستان": g("price_afn"),
            "🇹🇷 لیر ترکیه": g("price_try"),
            "🇦🇪 درهم امارات": g("price_aed"),
            "🇸🇦 ریال عربستان": g("price_sar"),
            "🇰🇼 دینار کویت": g("price_kwd"),
            "🇶🇦 ریال قطر": g("price_qar"),
            "🇦🇿 منات آذربایجان": g("price_azn"),
            "🇦🇲 درام ارمنستان": g("price_amd"),
            "🇬🇪 لاری گرجستان": g("price_gel"),
            "🇷🇺 روبل روسیه": g("price_rub"),
        }
    except: return {}

# --- منبع 2: TGJU پروفایل تک تک ---
def source_tgju_profile():
    urls = {
        "دلار 🇺🇸": "https://www.tgju.org/profile/price_dollar_rl",
        "یورو 🇪🇺": "https://www.tgju.org/profile/price_eur",
        "طلا 18 عیار 🥇": "https://www.tgju.org/profile/geram18",
        "سکه امامی 🪙": "https://www.tgju.org/profile/sekee",
        "بیت‌کوین ₿": "https://www.tgju.org/profile/crypto-bitcoin",
        "تتر 💵": "https://www.tgju.org/profile/crypto-tether",
        "🇮🇶 دینار عراق": "https://www.tgju.org/profile/price_iqd",
        "🇦🇫 افغانی افغانستان": "https://www.tgju.org/profile/price_afn",
        "🇹🇷 لیر ترکیه": "https://www.tgju.org/profile/price_try",
        "🇦🇪 درهم امارات": "https://www.tgju.org/profile/price_aed",
        "🇸🇦 ریال عربستان": "https://www.tgju.org/profile/price_sar",
        "🇰🇼 دینار کویت": "https://www.tgju.org/profile/price_kwd",
        "🇶🇦 ریال قطر": "https://www.tgju.org/profile/price_qar",
        "🇦🇿 منات آذربایجان": "https://www.tgju.org/profile/price_azn",
        "🇦🇲 درام ارمنستان": "https://www.tgju.org/profile/price_amd",
        "🇬🇪 لاری گرجستان": "https://www.tgju.org/profile/price_gel",
        "🇷🇺 روبل روسیه": "https://www.tgju.org/profile/price_rub",
    }
    out = {}
    for name, url in urls.items():
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            soup = BeautifulSoup(r.text, "html.parser")
            # دنبال عدد داخل تگ مخصوص قیمت می‌گردیم، نه هر عددی تو صفحه
            el = soup.select_one('[data-col="info.last_trade.PDrCotVal"]')
            if el:
                v = clean_num(el.get_text())
                if v: out[name] = v // 10 if v > 1000000 else v
                continue
            el2 = soup.select_one(".info-price span")
            if el2:
                v = clean_num(el2.get_text())
                if v: out[name] = v
        except: pass
    return out

# --- منبع 3: جستجو در DuckDuckGo (مثل گوگل ولی ربات رو بلاک نمی‌کنه) ---
def source_search(query):
    try:
        r = requests.get("https://html.duckduckgo.com/html/", params={"q": query}, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        text = soup.get_text()
        nums = re.findall(r"(\d[\d٬,]{5,})", text)
        for n in nums:
            v = clean_num(n)
            if v and v > 1000:
                return v
    except: pass
    return None

def get_all_prices():
    # اول منبع 1
    p1 = source_tgju_ajax()
    # بعد منبع 2 برای اونایی که خالی موندن
    p2 = source_tgju_profile()
    final = {}
    keys = list(p1.keys()) or list(p2.keys())
    for k in keys:
        v = p1.get(k) or p2.get(k)
        # اگه هنوز خالی بود، برو سرچ کن
        if not v:
            q = f"قیمت {k} امروز به تومان"
            v = source_search(q)
        final[k] = v
    # چک: اگه همه یکی شدن، یعنی منبع خرابه، دوباره با سرچ بگیر
    vals = [v for v in final.values() if v]
    if vals and len(set(vals)) < 3:
        for k in final:
            v = source_search(f"قیمت {k} امروز")
            if v: final[k] = v
    return final

def format_price(v):
    if not v: return "--"
    try: return format(int(v), ",")
    except: return str(v)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! برای دیدن قیمت‌ها بزن /price")

async def price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("دارم از چند تا منبع قیمت می‌گیرم، 20 ثانیه صبر کن...")
    prices = get_all_prices()
    msg = "💰 قیمت‌های لحظه‌ای:\n\n"
    for k, v in prices.items():
        msg += f"{k}: {format_price(v)} تومان\n"
    await update.message.reply_text(msg)

def main():
    threading.Thread(target=run_flask, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", price))
    app.run_polling()

if __name__ == "__main__":
    main()
