import os
import time
import threading
import requests
from flask import Flask

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
PORT = int(os.environ.get("PORT", 10000))

app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is running"

def get_prices():
    try:
        url = "https://api.tgju.org/v1/market/indicator/summary-table-data/"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=20)
        data = r.json()
        items = data.get("data", [])
        prices = {}
        for item in items:
            title = item.get("title", "")
            p = item.get("p", "")
            prices[title] = p
        return prices
    except Exception as e:
        print("Price fetch error:", e)
        return {}

def make_msg():
    prices = get_prices()
    if not prices:
        return "در حال حاضر قيمت در دسترس نيست. چند دقيقه ديگر دوباره تلاش کنيد."

    def get(key, default="نامشخص"):
        return prices.get(key, default)

    msg = (
        "قيمت لحظه‌اي (تومان)\n"
        "------------------------\n"
        f"دلار آمريکا: {get('دلار')}\n"
        f"يورو: {get('يورو')}\n"
        f"پوند: {get('پوند')}\n"
        f"درهم امارات: {get('درهم امارات')}\n"
        f"لير ترکيه: {get('لیر ترکیه')}\n"
        f"سکه امامي: {get('سکه امامی')}\n"
        f"سکه بهار آزادي: {get('سکه بهار آزادی')}\n"
        f"گرم طلاي 18 عيار: {get('طلای 18 عیار / 750')}\n"
        f"انس طلا: {get('انس طلا')}\n"
        f"بيت‌کوين: {get('بیت کوین')}\n"
    )
    return msg

def send_message(chat_id, text):
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=20)
    except Exception as e:
        print("Send error:", e)

def bot_loop():
    if not BOT_TOKEN:
        print("BOT_TOKEN is not set")
        return
    offset = 0
    print("Bot started")
    while True:
        try:
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
            r = requests.get(url, params={"offset": offset, "timeout": 30}, timeout=40)
            data = r.json()
            for update in data.get("result", []):
                offset = update["update_id"] + 1
                message = update.get("message", {})
                chat_id = message.get("chat", {}).get("id")
                text = message.get("text", "")
                if not chat_id:
                    continue
                if text in ["/start", "/price", "قيمت"]:
                    send_message(chat_id, "در حال دريافت قيمت... لطفا صبر کنيد")
                    msg = make_msg()
                    send_message(chat_id, msg)
                else:
                    send_message(chat_id, "براي ديدن قيمت، /price را بفرستيد")
        except Exception as e:
            print("Bot loop error:", e)
            time.sleep(5)

if __name__ == "__main__":
    t = threading.Thread(target=bot_loop, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=PORT)
