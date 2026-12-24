import hmac
import os
from http.server import BaseHTTPRequestHandler

import httpx
import telebot

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
INCEPTION_API_KEY = os.environ["INCEPTION_API_KEY"]
# Telegram sends this value back in a header with every update (see README).
WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")

MAX_BODY_BYTES = 1_000_000
MAX_REPLY_CHARS = 4096  # Telegram's limit for one message

if not WEBHOOK_SECRET:
    print("WARNING: TELEGRAM_WEBHOOK_SECRET is not set, so requests are not verified.", flush=True)

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN, threaded=False)


def is_from_telegram(received_secret):
    """Check the secret header. Without a configured secret, accept everything."""
    if not WEBHOOK_SECRET:
        return True
    return hmac.compare_digest((received_secret or "").encode(), WEBHOOK_SECRET.encode())


def ask_ai(user_text):
    headers = {
        "Authorization": f"Bearer {INCEPTION_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "mercury-2",
        "reasoning_effort": "low",
        "messages": [{"role": "user", "content": user_text}]
    }
    with httpx.Client(timeout=25) as client:
        response = client.post(
            "https://api.inceptionlabs.ai/v1/chat/completions",
            json=payload,
            headers=headers
        )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


@bot.message_handler(content_types=['text'])
def handle_text(message):
    print("HANDLER TRIGGERED (text)", flush=True)
    try:
        ai_reply = ask_ai(message.text)
    except Exception as e:
        ai_reply = "Sorry, I encountered an error talking to the AI service."
        print(f"AI Error: {type(e).__name__}", flush=True)
    bot.reply_to(message, ai_reply[:MAX_REPLY_CHARS])


@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    print("HANDLER TRIGGERED (photo)", flush=True)
    bot.reply_to(message, "📷 I received your photo, but I can't analyze images yet — only text. Feel free to describe what's in it and I'll help with that!")


@bot.message_handler(content_types=['document'])
def handle_document(message):
    print("HANDLER TRIGGERED (document)", flush=True)
    bot.reply_to(message, f"📄 I received your file \"{message.document.file_name}\", but I can't read file contents yet — only text messages for now.")


@bot.message_handler(content_types=['voice'])
def handle_voice(message):
    print("HANDLER TRIGGERED (voice)", flush=True)
    bot.reply_to(message, "🎤 I received your voice message, but I can't transcribe audio yet — only text for now.")


@bot.message_handler(content_types=['video', 'video_note'])
def handle_video(message):
    print("HANDLER TRIGGERED (video)", flush=True)
    bot.reply_to(message, "🎥 I received your video, but I can't analyze video yet — only text for now.")


@bot.message_handler(content_types=['sticker'])
def handle_sticker(message):
    print("HANDLER TRIGGERED (sticker)", flush=True)
    bot.reply_to(message, "😄 Nice sticker! I can only respond to text messages for now.")


@bot.message_handler(content_types=['audio'])
def handle_audio(message):
    print("HANDLER TRIGGERED (audio)", flush=True)
    bot.reply_to(message, "🎵 I received your audio file, but I can't process audio yet — only text for now.")


class handler(BaseHTTPRequestHandler):
    def _respond(self, status, body):
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if not is_from_telegram(self.headers.get("X-Telegram-Bot-Api-Secret-Token")):
            self._respond(403, b"Forbidden")
            return

        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            content_length = 0
        if not 0 < content_length <= MAX_BODY_BYTES:
            self._respond(400, b"Bad request")
            return

        # Always answer 200 from here on, so Telegram does not resend the update.
        try:
            update = telebot.types.Update.de_json(self.rfile.read(content_length).decode("utf-8"))
            bot.process_new_updates([update])
            self._respond(200, b"OK")
        except Exception as e:
            print(f"WEBHOOK ERROR: {type(e).__name__}", flush=True)
            self._respond(200, b"Error logged")
