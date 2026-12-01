
import os
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")

# برای اینکه سایت‌ها ما رو ربات تشخیص ندن و بلاک نکنن
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_brs():
    try:
        r = requests.get("https://api.allorigins.win/raw?url=https://brsapi.ir/FreeTsetmcBourseApi/Api_Free_Gold_Currency.json", headers=HEADERS, timeout=20)
        # brsapi لیست میده، ما تبدیلش میکنیم به دیکشنری
        out = {}
        for item in d:
            out[item.get('symbol', '')] = item.get('price')
        return out
    except:
        return {}

def get_nobitex_usdt():
    try:
        r = requests.get("https://api.nobitex.ir/market/stats?srcCurrency=usdt&dstCurrency=rls", headers=HEADERS, timeout=10)
        return float(r.json()['stats']['usdt-rls']['latest'])
    except:
        return None

def get_price(name):
    brs = get_brs()
    # اسم‌ها در BRS
    mapping = {
        "دلار آمریکا": "USD",
        "یورو": "EUR",
        "تتر": "USDT",
        "طلای 18 عیار": "GOLD_18",
        "سکه امامی": "SEKE_EMAMI",
    }
    if name == "تتر":
        usdt = get_nobitex_usdt()
        if usdt:
            return usdt
    # تلاش از BRS
    key = mapping.get(name)
    if key and key in brs and brs[key]:
        return float(str(brs[key]).replace(",", ""))
    return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["دلار آمریکا", "تتر"], ["یورو", "طلای 18 عیار"], ["سکه امامی"]]
    await update.message.reply_text("قیمت رو انتخاب کن 👇", reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True))

async def show(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text
    price = get_price(name)
    if price:
        await update.message.reply_text(f"{name}: {price:,.0f} تومان")
    else:
        await update.message.reply_text("فعلاً قیمت در دسترس نیست، دوباره تلاش کن 🔄")

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, show))
    print("Bot is running...")
    app.run_polling()
