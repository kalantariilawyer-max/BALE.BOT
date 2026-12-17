import requests
import json
import time
import threading
import os
from http.server import HTTPServer, BaseHTTPRequestHandler

# ================= تنظیمات =================
AI_API_KEY = "sk-bsv0FUlkXNch9FmwU9XBlI81HifGwHCOrtenR6Ne9DIQpO2k" 
AI_URL = "https://api.gapgpt.app/v1/chat/completions"

BALE_TOKENS = ["1259089716:LUlKgHHfs8fAgk4KEkDEj4KOAiATIdMCx0I", "1766837022:0uET8V2WFrBly4AOofQ6-M9sinAw03cE9EY"]

OFFICE_NAME = "⚖️ دفتر وکالت اکبر کلانتری ⚖️"
ADMIN_USERNAMES = ["Edalat_khahan_nikomanesh"] 
WELCOME_PHOTO = "https://i.ibb.co/2YjTfTnL/image-full-3941861133-1.jpg" 
WELCOME_TEXT = "سلام و درود بر شما 🙏\n\nبه سامانه هوشمند دفتر وکالت خوش آمدید. ✨"
LAT, LON = 35.69704164675403, 51.25442710834557

admin_ids = set()

# ================= سرور ضد-مرگ لیارا =================
class DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Healthy")

def start_dummy_server():
    port = int(os.environ.get("PORT", 8080))
    print(f"🌐 Dummy server starting on port {port}...")
    try:
        server = HTTPServer(('0.0.0.0', port), DummyHandler)
        server.serve_forever()
    except Exception as e:
        print(f"❌ Dummy server error: {e}")

# ================= توابع اصلی =================
def get_ai_response(text):
    try:
        res = requests.post(
            AI_URL, 
            json={"model": "gpt-4o", "messages": [{"role": "user", "content": text}]}, 
            headers={'Authorization': f'Bearer {AI_API_KEY}'}, 
            timeout=20
        )
        return res.json()['choices'][0]['message']['content']
    except Exception as e:
        print(f"❌ AI Error: {e}")
        return "سیستم AI فعلاً در دسترس نیست."

def call_api(token, method, params=None):
    try:
        url = f"https://tapi.bale.ai/bot{token}/{method}"
        if method == "getUpdates":
            r = requests.get(url, params=params, timeout=30)
        else:
            r = requests.post(url, json=params, timeout=30)

        if r.status_code != 200:
            print(f"❌ BALE API ERROR ({method}): {r.status_code} - {r.text}")
            return None
        return r.json()
    except Exception as e:
        print(f"❌ CONNECTION ERROR: {e}")
        return None

def process_message(token, msg):
    global admin_ids
    try:
        cid = msg["chat"]["id"]
        fname = msg["from"].get("first_name", "کاربر")

        uname = msg["from"].get("username", "")

        if uname in ADMIN_USERNAMES: 
            admin_ids.add(cid)

        keyboard = {
            "keyboard": [
                [{"text": "🤖 مشاوره هوشمند (AI)"}], 
                [{"text": "🟢 درخواست تماس فوری", "request_contact": True}], 
                [{"text": "🔵 ارسال مدارک پرونده"}, {"text": "🟡 پیگیری وضعیت"}], 
                [{"text": "📞 تلفن و ساعت کاری"}, {"text": "🏢 آدرس دفتر"}, {"text": "📍 نقشه (لوکیشن)"}]
            ], 
            "resize_keyboard": True
        }

        if "contact" in msg:
            phone = msg['contact']['phone_number']
            for aid in admin_ids: 
                call_api(token, "sendMessage", {"chat_id": aid, "text": f"🚨 تماس جدید از بله\n{fname}\n{phone}"})
            call_api(token, "sendMessage", {"chat_id": cid, "text": "✅ شماره شما دریافت شد.", "reply_markup": keyboard})
            return

        if "text" in msg:
            txt = msg["text"]
            if txt == "/start":
                call_api(token, "sendPhoto", {"chat_id": cid, "photo": WELCOME_PHOTO, "caption": WELCOME_TEXT})
                call_api(token, "sendMessage", {"chat_id": cid, "text": "لطفاً گزینه‌ای را انتخاب کنید:", "reply_markup": keyboard})
            elif txt == "🤖 مشاوره هوشمند (AI)":
                call_api(token, "sendMessage", {"chat_id": cid, "text": "🤖 سوال خود را بنویسید. من آماده تحلیل پرونده شما هستم.", "reply_markup": keyboard})
            elif txt == "📞 تلفن و ساعت کاری":
                call_api(token, "sendMessage", {"chat_id": cid, "text": "⏳ ۱۷ الی ۲۰\n☎️ 02144526484\n📱 09120746035", "replymarkup": keyboard})
            elif txt == "🏢 آدرس دفتر":
                call_api(token, "sendMessage", {"chat_id": cid, "text": "🏢 تهران:تهرانسر.بلوار اصلی.نبش خیابان هجدهم مجتمع مهرگان پلاک 12 واحد 14", "reply_markup": keyboard})
            elif txt == "📍 نقشه (لوکیشن)":
                call_api(token, "sendLocation", {"chat_id": cid, "latitude": LAT, "longitude": LON})
            else:
                ans = get_ai_response(txt)
                call_api(token, "sendMessage", {"chat_id": cid, "text": f"🤖 {ans}", "reply_markup": keyboard})
                for aid in admin_ids: 
                    call_api(token, "sendMessage", {"chat_id": aid, "text": f"📩 پیام جدید در بله\nکاربر: {fname}\nسوال: {txt}\n\nپاسخ AI: {ans}"})
    except Exception as e:
        print(f"❌ Process Message Error: {e}")

def run_bot(token):
    offset = 0
    print(f"🚀 Bot started with token: {token[:10]}...")
    while True:
        try:
            updates = call_api(token, "getUpdates", {"offset": offset, "timeout": 20})
            if updates and "result" in updates:
                for update in updates["result"]:
                    if "message" in update:
                        process_message(token, update["message"])
                    offset = update["update_id"] + 1
            time.sleep(1)
        except Exception as e:
            print(f"❌ Bot Loop Error: {e}")
            time.sleep(5)

if __name__ == "__main__":
    # سرور ضد-مرگ
    threading.Thread(target=start_dummy_server, daemon=True).start()

    # اجرای توکن‌های بله
    for t in BALE_TOKENS:
        threading.Thread(target=run_bot, args=(t,), daemon=True).start()

    print("✅ ALL SYSTEMS STARTING... Please check your bot in Bale app.")
    while True:
        time.sleep(10)
