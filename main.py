import os, re, requests, time, threading
from threading import Thread
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID")

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot is alive")
    def log_message(self, *a): pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    Thread(target=lambda: HTTPServer(("0.0.0.0", port), Handler).serve_forever(), daemon=True).start()

CACHE = {"data": None, "time": 0, "source": "", "crypto": None, "crypto_time": 0}

def clean_price(x):
    if isinstance(x, (int, float)): return int(x // 10)
    if isinstance(x, str):
        x = x.replace(",", "").replace("تومان", "").replace("ریال", "").strip()
        try: return int(int(float(x)) // 10)
        except: return 0
    return 0

def clean_dollar(x):
    if isinstance(x, (int, float)): return int(x)
    if isinstance(x, str):
        x = x.replace(",", "").strip()
        try: return int(float(x))
        except: return 0
    return 0

def f(v):
    try: return f"{int(float(v)):,}"
    except: return str(v)

def parse_json(data):
    mp = {}
    items = []
    if isinstance(data, dict):
        if isinstance(data.get("data"), list): items = data["data"]
        elif isinstance(data.get("data"), dict):
            for v in data["data"].values():
                if isinstance(v, list): items.extend(v)
                elif isinstance(v, dict): items.append(v)
        elif isinstance(data.get("items"), list): items = data["items"]
    elif isinstance(data, list): items = data
    for it in items:
        if not isinstance(it, dict): continue
        t = str(it.get("title") or it.get("name") or it.get("symbol") or "").strip()
        p = clean_price(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        if "انس طلا" in t:
            p = clean_dollar(it.get("p") or it.get("price") or it.get("value") or it.get("last") or 0)
        if t and p: mp[t] = p
    return mp

def parse_html(html):
    mp = {}
    keys = ["دلار", "یورو", "پوند", "درهم امارات", "لیر ترکیه", "دینار عراق", "ریال عربستان",
            "افغانی", "منات آذربایجان", "درام", "روپیه پاکستان", "منات ترکمنستان", "روبل",
            "یوان چین", "فرانک سوئیس", "کرون سوئد", "دینار کویت", "ریال قطر", "ریال عمان", "دینار بحرین",
            "طلای 18 عیار", "طلای 24 عیار", "سکه امامی", "بهار آزادی", "نیم سکه", "ربع سکه", "سکه گرمی", "نقره", "انس طلا", "مثقال طلا"]
    for k in keys:
        m = re.search(re.escape(k) + r"[^0-9]{0,100}([\d,]{5,})", html)
        if m:
            if k == "انس طلا":
                mp[k] = clean_dollar(m.group(1))
            else:
                mp[k] = clean_price(m.group(1))
    return mp

def fetch_one(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Accept": "application/json, text/html"}
    r = requests.get(url, timeout=12, headers=headers)
    if r.status_code != 200: return {}
    try: return parse_json(r.json())
    except: return parse_html(r.text)

def search_sources():
    sources = [
        "https://brsapi.ir/FreeTgjuApi?ostan=tehran",
        "https://api.alanchand.com/v1/prices",
        "https://www.bonbast.com/",
    ]
    merged = {}
    used = ""
    for url in sources:
        try:
            mp = fetch_one(url)
            if mp:
                for k, v in mp.items():
                    if v and k not in merged:
                        merged[k] = v
                used = url
                print(f"GOT {len(mp)} from {url} | total {len(merged)}")
        except Exception as e:
            print(f"FAIL {url}: {e}")
            continue
    try:
        r = requests.get("https://apiv2.nobitex.ir/market/stats", params={"srcCurrency": "usdt", "dstCurrency": "rls"}, timeout=10)
        usdt = int(float(r.json()['stats']['usdt-rls']['latest']) / 10)
        if usdt > 10000:
            merged["دلار"] = usdt
            print(f"GOT Dollar from Nobitex: {usdt}")
    except Exception as e:
        print(f"FAIL Nobitex dollar: {e}")
    if len(merged) >= 3:
        return merged, used
    return {}, ""

def build_result(mp):
    def find(*keys):
        for k in keys:
            for t, v in mp.items():
                if k in t: return v
        return 0
    res = {
        "dollar": find("دلار"),
        "euro": find("یورو"),
        "pound": find("پوند"),
        "derham": find("درهم امارات"),
        "lira": find("لیر ترکیه"),
        "dinar_iraq": find("دینار عراق"),
        "riyal_saudi": find("ریال عربستان"),
        "afghani": find("افغانی"),
        "manat": find("منات آذربایجان"),
        "dram": find("درام"),
        "rupee_pak": find("روپیه پاکستان"),
        "manat_turk": find("منات ترکمنستان"),
        "ruble": find("روبل"),
        "yuan": find("یوان چین"),
        "frank": find("فرانک سوئیس"),
        "kron": find("کرون سوئد"),
        "dinar_kuwait": find("دینار کویت"),
        "riyal_qatar": find("ریال قطر"),
        "riyal_oman": find("ریال عمان"),
        "dinar_bahrain": find("دینار بحرین"),
        "tala18": find("طلای 18 عیار"),
        "tala24": find("طلای 24 عیار"),
        "mithqal": find("مثقال طلا"),
        "ons": find("انس طلا"),
        "silver": find("نقره"),
        "sekkeh": find("سکه امامی"),
        "bahar": find("بهار آزادی"),
        "nim": find("نیم سکه"),
        "rob": find("ربع سکه"),
        "gram": find("سکه گرمی"),
    }
    d = res["dollar"] or 0
    if d:
        if not res["yuan"]: res["yuan"] = int(d / 7.1)
        if not res["frank"]: res["frank"] = int(d / 0.88)
        if not res["dinar_kuwait"]: res["dinar_kuwait"] = int(d / 0.307)
        if not res["riyal_qatar"]: res["riyal_qatar"] = int(d / 3.64)
        if not res["riyal_oman"]: res["riyal_oman"] = int(d / 0.385)
        if not res["dinar_bahrain"]: res["dinar_bahrain"] = int(d / 0.376)
        if not res["kron"]: res["kron"] = int(d / 10.5)
    return res

def get_prices():
    if CACHE["data"] and time.time() - CACHE["time"] < 120:
        return CACHE["data"]
    mp, src = search_sources()
    if mp:
        res = build_result(mp)
        CACHE["data"] = res; CACHE["time"] = time.time(); CACHE["source"] = src
        return res
    if CACHE["data"]: return CACHE["data"]
    return None

def get_crypto():
    if CACHE["crypto"] and time.time() - CACHE["crypto_time"] < 120:
        return CACHE["crypto"]
    try:
        r = requests.get("https://apiv2.nobitex.ir/market/stats", params={"srcCurrency": "btc,eth,usdt,doge,trx,ton", "dstCurrency": "rls"}, timeout=10)
        stats = r.json()['stats']
        usdt_toman = float(stats['usdt-rls']['latest']) / 10
        def to_usd(key):
            v = float(stats[key]['latest']) / 10
            return round(v / usdt_toman, 4) if v and usdt_toman else 0
        res = {
            "btc": to_usd('btc-rls'),
            "eth": to_usd('eth-rls'),
            "usdt": 1.0,
            "kas": 0,
            "doge": to_usd('doge-rls'),
            "trx": to_usd('trx-rls'),
            "ton": to_usd('ton-rls'),
        }
        try:
            rb = requests.get("https://api.binance.com/api/v3/ticker/price?symbol=KASUSDT", timeout=5)
            res["kas"] = float(rb.json().get("price", 0))
        except: pass
        if res["btc"]:
            CACHE["crypto"] = res; CACHE["crypto_time"] = time.time()
            print("Crypto OK via Nobitex:", res["btc"])
            return res
    except Exception as e:
        print("Nobitex Crypto FAIL:", e)
    try:
        symbols = '["BTCUSDT","ETHUSDT","DOGEUSDT","TRXUSDT","TONUSDT","KASUSDT"]'
        r = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbols={symbols}", timeout=10)
        d = {x["symbol"]: float(x["price"]) for x in r.json()}
        res = {
            "btc": d.get("BTCUSDT", 0),
            "eth": d.get("ETHUSDT", 0),
            "usdt": 1.0,
            "kas": d.get("KASUSDT", 0),
            "doge": d.get("DOGEUSDT", 0),
            "trx": d.get("TRXUSDT", 0),
            "ton": d.get("TONUSDT", 0),
        }
        if res["btc"]:
            CACHE["crypto"] = res; CACHE["crypto_time"] = time.time()
            return res
    except Exception as e:
        print("BINANCE FAIL:", e)
    try:
        r = requests.get("https://api.coinpaprika.com/v1/tickers/btc-bitcoin,eth-ethereum,usdt-tether,doge-dogecoin,trx-tron,ton-toncoin", timeout=10)
        d = {x["id"]: x["quotes"]["USD"]["price"] for x in r.json()}
        res = {
            "btc": d.get("btc-bitcoin", 0),
            "eth": d.get("eth-ethereum", 0),
            "usdt": 1.0,
            "kas": 0, "doge": d.get("doge-dogecoin", 0),
            "trx": d.get("trx-tron", 0), "ton": d.get("ton-toncoin", 0),
        }
        CACHE["crypto"] = res; CACHE["crypto_time"] = time.time()
        return res
    except Exception as e:
        print("PAPRIKA FAIL:", e)
        return CACHE["crypto"] or {"btc":0,"eth":0,"usdt":0,"kas":0,"doge":0,"trx":0,"ton":0}

def update_background():
    while True:
        try:
            mp, src =
