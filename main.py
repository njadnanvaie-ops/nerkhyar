import os, re, json, requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
GROQ_KEY = os.environ.get("GROQ_API_KEY")

def get_prices_groq():
    try:
        r = requests.get("https://api.tgju.org/v1/market/indicator/summary-table-data/currency", timeout=15)
        data = r.json()
        text = json.dumps(data, ensure_ascii=False)[:8000]
    except:
        return None

    prompt = f"""از این داده قیمت دلار، یورو، درهم، سکه امامی، سکه بهار، نیم سکه، ربع سکه، گرم طلا 18 عیار و انس طلا رو پیدا کن. فقط JSON برگردون مثل این:
{{"dollar": 0, "euro": 0, "derham": 0, "sekkeh": 0, "bahar": 0, "nim": 0, "rob": 0, "tala": 0, "ons": 0}}
داده: {text}"""

    try:
        res = requests.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
            json={"model": "llama-3.1-8b-instant", "messages": [{"role": "user", "content": prompt}], "temperature": 0},
            timeout=20)
        content = res.json()["choices"][0]["message"]["content"]
        m = re.search(r"\{.*\}", content, re.DOTALL)
        return json.loads(m.group(0))
    except Exception as e:
        print("Groq error:", e)
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    p = get_prices_groq()
    if not p:
        await update.message.reply_text("سعی مجدد - سرور شلوغه، دوباره /start بزن")
        return
    msg = f"""💵 دلار: {p['dollar']:,}
💶 یورو: {p['euro']:,}
🇦🇪 درهم: {p['derham']:,}
🪙 سکه امامی: {p['sekkeh']:,}
🪙 سکه بهار: {p['bahar']:,}
🪙 نیم سکه: {p['nim']:,}
🪙 ربع سکه: {p['rob']:,}
✨ طلا 18 عیار: {p['tala']:,}
🌍 انس طلا: {p['ons']:,}
"""
    await update.message.reply_text(msg)

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.run_polling()
