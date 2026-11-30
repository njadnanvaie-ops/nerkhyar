import requests, time

TOKEN = "9021383946:AAGGPZgA8S6Sa6PDKrNmUoa8DxRWMMjAVIQ"
CHANNEL = "@nerkhyar_ir"

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": CHANNEL, "text": msg, "parse_mode": "HTML"})

def to_toman(val):
    try:
        n = float(str(val).replace(",", "").replace("٬", ""))
        return f"{int(n/10):,}"
    except:
        return "---"

def get_raw(d, *keys):
    for k in keys:
        try:
            return d['current'][k]['p']
        except:
            continue
    return "---"

def get(d, *keys):
    return to_toman(get_raw(d, *keys))

def get_crypto():
    try:
        r = requests.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,kaspa&vs_currencies=usd", timeout=20)
        j = r.json()
        return j['bitcoin']['usd'], j['kaspa']['usd']
    except:
        return 0, 0

def run():
    r = requests.get("https://call1.tgju.org/ajax.json", timeout=20)
    d = r.json()
    dollar = get(d, 'price_dollar_rl')
    gold = get(d, 'geram18')
    coin = get(d, 'sekee')
    lira = get(d, 'price_try')
    dinar = get(d, 'price_iqd')
    afghani = get(d, 'price_afn')
    manat_az = get(d, 'price_azn')
    dram = get(d, 'price_amd')
    manat_tm = get(d, 'price_tmt')
    rupee_pk = get(d, 'price_pkr')
    dirham = get(d, 'price_aed')
    riyal_qa = get(d, 'price_qar')
    dinar_kw = get(d, 'price_kwd')
    rial_om = get(d, 'price_omr')
    dinar_bh = get(d, 'price_bhd')
    riyal_sa = get(d, 'price_sar')
    tether_toman = get(d, 'crypto-tether-irr', 'crypto-tether')
    try:
        tether_num = float(str(tether_toman).replace(",", ""))
    except:
        tether_num = 0
    btc_usd, kaspa_usd = get_crypto()
    btc_toman = f"{int(btc_usd * tether_num):,}" if btc_usd else "---"
    kaspa_toman = f"{int(kaspa_usd * tether_num):,}" if kaspa_usd else "---"
    msg = f"""📊 <b>نرخ یار | قیمت لحظه‌ای (تومان)</b>"""

💵 دلار آمریکا: {dollar} تومان
🪙 طلای 18 عیار: {gold} تومان
🪙 سکه تمام: {coin} تومان

🌍 <b>پول همسایه‌ها (تومان):</b>
🇹🇷 لیر ترکیه: {lira} تومان
🇮🇶 دینار عراق: {dinar} تومان
🇦🇫 افغانی افغانستان: {afghani} تومان
🇦🇿 منات آذربایجان: {manat_az} تومان
🇦🇲 درام ارمنستان: {dram} تومان
🇹🇲 منات ترکمنستان: {manat_tm} تومان"""
    print(msg)
except Exception as e:
    print(e)
