import os
import re
import requests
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

def clean_price(text):
    if not text:
        return None
    text = text.replace("٬", "").replace(",", "").replace("تومان", "").replace("ریال", "").strip()
    m = re.search(r"(\d+)", text)
    return m.group(1) if m else None

def fetch_price(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        el = soup.select_one(".info-price")
        if el:
            p = clean_price(el.get_text())
            if p and len(p) >= 4 and p != "0":
                return p
        text = soup.get_text()
        nums = re.findall(r"(\d[\d٬,]{4,})", text)
        nums = [n.replace("٬","").replace(",","") for n in nums]
        nums = [n for n in nums if n != "0" and len(n) >= 4 and not n.startswith("0")]
        if nums:
            return nums[0]
        return None
    except Exception:
        return None

def format_price(v):
    if not v:
        return "--"
    try:
        return format(int(v), ",")
    except:
        return v

def get_all_prices():
    p = {}
    p["دلار 🇺🇸"] = fetch_price("https://www.tgju.org/profile/price_dollar_rl")
    p["یورو 🇪🇺"] = fetch_price("https://www.tgju.org/profile/price_eur")
    p["طلا 18 عیار 🥇"] = fetch_price("https://www.tgju.org/profile/geram18")
    p["سکه امامی 🪙"] = fetch_price("https://www.tgju.org/profile/sekee")
    p["بیت‌کوین ₿"] = fetch_price("https://www.tgju.org/profile/crypto-bitcoin")
    p["تتر 💵"] = fetch_price("https://www.tgju.org/profile/crypto-tether")
    p["🇮🇶 دینار عراق"] = fetch_price("https://www.tgju.org/profile/price_iqd")
    p["🇦🇫 افغانی افغانستان"] = fetch_price("https://www.tgju.org/profile/price_afn")
    p["🇹🇷 لیر ترکیه"] = fetch_price("https://www.tgju.org/profile/price_try")
    p["🇦🇪 درهم امارات"] = fetch_price("https://www.tgju.org/profile/price_aed")
    p["🇸🇦 ریال عربستان"] = fetch_price("https://www.tgju.org/profile/price_sar")
    p["🇰🇼 دینار کویت"] = fetch_price("https://www.tgju.org/profile/price_kwd")
    p["🇶🇦 ریال قطر"] = fetch_price("https://www.tgju.org/profile/price_qar")
    p["🇦🇿 منات آذربایجان"] = fetch_price("https://www.tgju.org/profile/price_azn")
    p["🇦🇲 درام ارمنستان"] = fetch_price("https://www.tgju.org/profile/price_amd")
    p["🇬🇪 لاری گرجستان"] = fetch_price("https://www.tgju.org/profile/price_gel")
    p["🇷🇺 روبل روسیه"] = fetch_price("https://www.tgju.org/profile/price_rub")
    return p

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! برای دیدن قیمت‌ها بزن /price")

async def price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("دارم قیمت‌ها رو می‌گیرم، چند ثانیه صبر کن...")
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
