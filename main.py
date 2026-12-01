import os
import re
import requests
from bs4 import BeautifulSoup
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN")

def search_in_web(query):
    try:
        url = f"https://html.duckduckgo.com/html/?q={query}"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(r.text, 'html.parser')
        links = []
        for a in soup.find_all('a', class_='result__a'):
            links.append(a.get('href'))
        return links[:5]
    except:
        return []

def read_price_from_site(site_url, keywords):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(site_url, headers=headers, timeout=10)
        text = BeautifulSoup(r.text, 'html.parser').get_text()
        for kw in keywords:
            pattern = kw + r".{0,50}?([\d,]{6,})"
            m = re.search(pattern, text)
            if m:
                return m.group(1)
        return None
    except:
        return None

def find_price_smart(name_fa, keywords):
    query = f"قیمت {name_fa} امروز"
    sites = search_in_web(query)
    for site in sites:
        price = read_price_from_site(site, keywords)
        if price:
            return price
    return "---"

def get_all_prices():
    p = {}
    p['dollar'] = find_price_smart("دلار", ["دلار", "USD"])
    p['gold18'] = find_price_smart("طلای 18 عیار", ["18 عیار", "طلای 18"])
    p['coin'] = find_price_smart("سکه تمام", ["سکه تمام"])
    p['lira'] = find_price_smart("لیر ترکیه", ["لیر", "ترکیه"])
    p['dinar_iq'] = find_price_smart("دینار عراق", ["دینار عراق"])
    p['afghani'] = find_price_smart("افغانی", ["افغانی"])
    p['manat_az'] = find_price_smart("منات آذربایجان", ["منات"])
    p['dram'] = find_price_smart("درام ارمنستان", ["درام"])
    p['manat_tm'] = find_price_smart("منات ترکمنستان", ["ترکمنستان"])
    p['rupee_pk'] = find_price_smart("روپیه پاکستان", ["روپیه"])
    p['dirham'] = find_price_smart("درهم امارات", ["درهم"])
    p['riyal_qa'] = find_price_smart("ریال قطر", ["قطر"])
    p['dinar_kw'] = find_price_smart("دینار کویت", ["کویت"])
    p['rial_om'] = find_price_smart("ریال عمان", ["عمان"])
    p['dinar_bh'] = find_price_smart("دینار بحرین", ["بحرین"])
    p['riyal_sa'] = find_price_smart("ریال عربستان", ["عربستان"])
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,tether,kaspa&vs_currencies=usd", timeout=10).json()
        p['btc'] = f"{r['bitcoin']['usd']:,}"
        p['usdt'] = f"{r['tether']['usd']}"
        p['kaspa'] = f"{r['kaspa']['usd']}"
    except:
        p['btc'] = p['usdt'] = p['kaspa'] = "---"
    return p

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام! بزن /price تا خودم برم توی وب بگردم 🔍")

async def price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("دارم توی وب میگردم... 🔍 یه لحظه صبر کن")
    p = get_all_prices()
    msg = f"""📊 **قیمت لحظه‌ای**

💵 دلار آمریکا: {p['dollar']}
🥇 طلای ۱۸ عیار: {p['gold18']}
🪙 سکه تمام: {p['coin']}

🌍 **پول همسایه‌ها**
🇹🇷 لیر ترکیه: {p['lira']}
🇮🇶 دینار عراق: {p['dinar_iq']}
🇦🇫 افغانی: {p['afghani']}
🇦🇿 منات آذربایجان: {p['manat_az']}
🇦🇲 درام ارمنستان: {p['dram']}
🇹🇲 منات ترکمنستان: {p['manat_tm']}
🇵🇰 روپیه پاکستان: {p['rupee_pk']}
🇦🇪 درهم امارات: {p['dirham']}
🇶🇦 ریال قطر: {p['riyal_qa']}
🇰🇼 دینار کویت: {p['dinar_kw']}
🇴🇲 ریال عمان: {p['rial_om']}
🇧🇭 دینار بحرین: {p['dinar_bh']}
🇸🇦 ریال عربستان: {p['riyal_sa']}

₿ **کریپتو**
₿ بیت کوین: {p['btc']} $
💲 تتر: {p['usdt']} $
🅺 کاسپا: {p['kaspa']} $
"""
    await update.message.reply_text(msg, parse_mode='Markdown')

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", price))
    app.run_polling()

if __name__ == "__main__":
    main()
