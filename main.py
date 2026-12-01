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

def get_items():
    try:
        url = "https://api.tgju.org/v1/market/indicator/summary-table-data/"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=20)
        data = r.json()
        items = data.get("data", [])
        return items
    except Exception as e:
        print("Price fetch error:", e)
        return []

def make_msg():
    items = get_items()
    if not items:
        return "Gheymat dar dastres nist. Chand daghighe digar talash konid."
    msg = ""
    count = 0
    for item in items:
        title = item.get("title", "")
        p = item.get("p", "")
        if not title or not p:
            continue
        msg += f"{title}: {p} Toman\n"
        count += 1
        if count >= 12:
            break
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
                if text in ["/start", "/price"]:
                    send_message(chat_id, "Dar hal daryaft gheymat...")
                    msg = make_msg()
                    send_message(chat_id, msg)
                else:
                    send_message(chat_id, "Baraye didan gheymat, /price ra befrestid")
        except Exception as e:
            print("Bot loop error:", e)
            time.sleep(5)

if __name__ == "__main__":
    t = threading.Thread(target=bot_loop, daemon=True)
    t.start()
    app.run(host="0.0.0.0", port=PORT)
