import os
import re
import requests
from flask import Flask
import threading
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

# ---------- Flask برای رندر ----------
app_flask = Flask(__name__)

@app_flask.route('/')
def home():
    return "Bot is alive!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host='0.0.0.0', port=port)

# ---------- تابع های کمکی ----------
def clean_price(text):
    if not text:
        return None
    text = text.replace("٬", "").replace(",", "").replace("تومان", "").replace("ریال", "").strip()
    m = re.search(r"(\d+)", text)
    return m.group(1) if m else None

def fetch_price(url, selector=None):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        if selector:
            el = soup.select_one(selector)
            if el:
                return clean_price(el.get_text())
        text = soup.get_text()
        m = re.search(r"(\d[\d٬,]{5,})", text)
        return clean_price(m.group(1)) if m else None
    except Exception:
        return None

def get_all_prices():
    prices = {}
    prices["دلار"] = fetch_price("https://www.tgju.org/profile/price_dollar_rl")
    prices["یورو"] = fetch_price("https://www.tgju.org/profile/price_eur")
    prices["طلا 18 عیار"] = fetch_price("https://www.tgju.org/profile/geram18")
    prices["سکه امامی"] = fetch_price("https://www.tgju.org/profile/sekee")
    prices["بیت‌کوین"] = fetch_price("https://www.tgju.org/profile/crypto-bitcoin")
    prices["تتر"] = fetch_price("https://www.tgju.org/profile/crypto-tether")
    return prices

# ---------- دستورات ربات ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! برای دیدن قیمت‌ها بزن /price")

async def price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("دارم قیمت‌ها رو می‌گیرم، چند ثانیه صبر کن...")
    prices = get_all_prices()
    msg = "💰 قیمت‌های لحظه‌ای:\n\n"
    for k, v in prices.items():
        if v:
            msg += f"{k}: {v} تومان\n"
        else:
            msg += f"{k}: --\n"
    await update.message.reply_text(msg)

# ---------- اجرای اصلی ----------
def main():
    threading.Thread(target=run_flask, daemon=True).start()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", price))
    app.run_polling()

if __name__ == "__main__":
    main()
