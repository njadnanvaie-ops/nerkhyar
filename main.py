import os, re, json, requests
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
GROQ_KEY = os.environ.get("GROQ_API_KEY")

# --- Fake web server for Render Free ---
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive")
    def log_message(self, *a):
        pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    Thread(target=lambda: HTTPServer(("0.0.0.0", port), Handler).serve_forever(), daemon=True).start()

def get_crypto():
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd", timeout=15)
        d = r.json()
        return {"bitcoin": d.get("bitcoin", {}).get("usd", 0), "kaspa": d.get("kaspa", {}).get("usd", 0)}
    except:
        return {"bitcoin": 0, "kaspa": 0}

def get_prices_groq():
    try:
        r = requests.get("https://api.tgju.org/v1/market/indicator/summary-table-data/currency", timeout=15)
        data = r.json()
        text = json.dumps(data, ensure_ascii=False)[:12000]
    except:
        return None

    prompt = f"""از این داده قیمت های زیر رو پیدا کن. فقط JSON برگردون، بدون هیچ توضیح اضافه:
{{"dollar": 0, "euro": 0, "derham": 0, "sekkeh": 0, "bahar": 0, "nim": 0, "rob": 0, "tala": 0, "ons": 0, "silver": 0, "afghani": 0, "dinar_iraq": 0, "lira": 0, "manat": 0, "dram": 0, "ruble": 0, "rupee_pak": 0}}
dollar=دلار, euro=یورو, derham=درهم امارات, sekkeh=سکه امامی, bahar=سکه بهار آزادی, nim=نیم سکه, rob=ربع سکه, tala=طلای 18 عیار, ons=انس طلا, silver=نقره, afghani=افغانی افغانستان, dinar_iraq=دینار عراق, lira=لیر ترکیه, manat=منات آذربایجان, dram=درام ارمنستان, ruble=روبل روسیه, rupee_pak=روپیه پاکستان
اگر چیزی پیدا نکردی 0 بذار.
داده: {{text}}"""

    try:
        res = requests.post("https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
            json={"model": "llama-3.1-8b-instant", "messages": [{"role": "user", "content": prompt}], "temperature": 0},
            timeout=25)
        content = res.json()["choices"][0]["message"]["content"]
        m = re.search(r"\\{.*\\}", content, re.DOTALL)
        return json.loads(m.group(0))
    except Exception as e:
        print("Groq error:", e)
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    p = get_prices_groq()
    if not p:
        await update.message.reply_text("سعی مجدد - سرور شلوغه، دوباره /start بزن")
        return
    c = get_crypto()
    def f(v):
        try: return f"{int(v):,}"
        except: return str(v)

    msg = f"""💵 دلار: {f(p.get('dollar',0))}
💶 یورو: {f(p.get('euro',0))}
🇦🇪 درهم: {f(p.get('derham',0))}

🌍 همسایه ها:
🇦🇫 افغانی: {f(p.get('afghani',0))}
🇮🇶 دینار عراق: {f(p.get('dinar_iraq',0))}
🇹🇷 لیر ترکیه: {f(p.get('lira',0))}
🇦🇿 منات آذربایجان: {f(p.get('manat',0))}
🇦🇲 درام ارمنستان: {f(p.get('dram',0))}
🇷🇺 روبل روسیه: {f(p.get('ruble',0))}
🇵🇰 روپیه پاکستان: {f(p.get('rupee_pak',0))}

🪙 سکه امامی: {f(p.get('sekkeh',0))}
🪙 سکه بهار: {f(p.get('bahar',0))}
🪙 نیم سکه: {f(p.get('nim',0))}
🪙 ربع سکه: {f(p.get('rob',0))}
✨ طلا 18 عیار: {f(p.get('tala',0))}
🌍 انس طلا: {f(p.get('ons',0))}
🥈 نقره: {f(p.get('silver',0))}

₿ بیت کوین: ${f(c['bitcoin'])}
🟣 کاسپا: ${c['kaspa']}
"""
    await update.message.reply_text(msg)

if __name__ == "__main__":
    keep_alive()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    print("Bot started...")
    app.run_polling()
