import os
import requests
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
HEADERS = {"User-Agent": "Mozilla/5.0"}

def get_brs():
    urls = [
        "https://api.allorigins.win/raw?url=https://brsapi.ir/FreeTsetmcBourseApi/Api_Free_Gold_Currency.json",
        "https://brsapi.ir/FreeTsetmcBourseApi/Api_Free_Gold_Currency.json",
    ]
    for url in urls:
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)
            data = r.json()
            out = {}
            items = data if isinstance(data, list) else data.get("data", [])
            for item in items:
                if not isinstance(item, dict):
                    continue
                # کلیدها رو کوچیک میکنیم که Symbol و symbol فرقی نکنه
                low = {str(k).lower(): v for k, v in item.items()}
                sym = low.get("symbol") or low.get("name") or low.get("title") or ""
                price = low.get("price") or low.get("p") or low.get("value") or 0
                if sym and price:
                    out[str(sym)] = price
                    # اسم فارسی رو هم ذخیره میکنیم
                    if low.get("name"):
                        out[str(low.get("name"))] = price
            if out:
                return out
        except Exception as e:
            print("BRS error:", e)
            continue
    return {}

def get_nobitex_usdt():
    try:
        r = requests.get("https://api.nobitex.ir/market/stats?srcCurrency=usdt&dstCurrency=rls", headers=HEADERS, timeout=10)
        return float(r.json()['stats']['usdt-rls']['latest'])
    except:
        return None

def get_price(name):
    if name == "تتر":
        usdt = get_nobitex_usdt()
        if usdt:
            return usdt
    brs = get_brs()
    mapping = {
        "دلار آمریکا": ["USD", "دلار", "دلار آمریکا"],
        "یورو": ["EUR", "یورو"],
        "طلای 18 عیار": ["GOLD_18", "18", "طلای 18 عیار", "گرم طلای 18 عیار"],
        "سکه امامی": ["SEKE_EMAMI", "سکه امامی", "سکه تمام بهار آزادی طرح جدید"],
        "تتر": ["USDT", "تتر"],
    }
    for key in mapping.get(name, [name]):
        if key in brs and brs[key]:
            try:
                return float(str(brs[key]).replace(",", ""))
            except:
                continue
    # اگه کلید دقیق پیدا نشد، دنبال اسم فارسی بگرد
    for k, v in brs.items():
        if name in str(k):
            try:
                return float(str(v).replace(",", ""))
            except:
                continue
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
