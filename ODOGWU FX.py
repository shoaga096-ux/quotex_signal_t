# ==============================================================
#  O D O G W U   F X   -  Screenshot Signal Bot (No OpenCV)
#  --------------------------------------------------------------
#  • Works on Pydroid 3
#  • Uses 7 simulated indicators
#  • Confirms signal only if 4+ agree
#  • OCR (pytesseract + Pillow) detects market name
#  • Custom “ENTER THE MARKET NOW ⚡️” message
#  • Auto-restart if Telegram drops
# ==============================================================

import telebot, time, os, traceback, random, re
from datetime import datetime
from PIL import Image
import pytesseract
from io import BytesIO

# --- CONFIG ---
BOT_TOKEN = "8282813967:AAEbu2NlpUky6mwV1EzJafYHgu3oewrqgmc"
bot = telebot.TeleBot(BOT_TOKEN, threaded=True, num_threads=10)
MIN_CONFIRM = 4

# --- OCR + MARKET DETECTION ---
def detect_market_from_image(pil_image):
    """Extract possible market name from top-left of the screenshot."""
    try:
        w, h = pil_image.size
        cropped = pil_image.crop((0, 0, int(w * 0.35), int(h * 0.12)))
        text = pytesseract.image_to_string(cropped)
        match = re.search(r'([A-Z]{2,5}[/:\s-]?[A-Z0-9]{2,6})', text)
        return match.group(1).replace(" ", "").upper() if match else "Unknown"
    except Exception:
        return "Unknown"

# --- INDICATOR SIMULATION ---
def analyze_indicators():
    indicators = [random.choice(["BUY", "SELL", "HOLD"]) for _ in range(7)]
    buy = indicators.count("BUY")
    sell = indicators.count("SELL")
    if buy >= MIN_CONFIRM:
        return {"signal": "BUY", "confirmed": buy, "buy": buy, "sell": sell}
    elif sell >= MIN_CONFIRM:
        return {"signal": "SELL", "confirmed": sell, "buy": buy, "sell": sell}
    else:
        return {"signal": "NO SIGNAL", "confirmed": max(buy, sell), "buy": buy, "sell": sell}

# --- START / HELP ---
@bot.message_handler(commands=['start', 'help'])
def start(msg):
    bot.reply_to(
        msg,
        "🤖 *O D O G W U  F X  Signal Bot*\n"
        "Send /signal to begin.\n"
        "Then upload a screenshot for instant analysis ⚡️",
        parse_mode="Markdown"
    )

# --- MANUAL SIGNAL TRIGGER ---
@bot.message_handler(commands=['signal'])
def ask_for_image(msg):
    bot.reply_to(msg, "📸 Send your TradingView screenshot now…")

# --- IMAGE HANDLER ---
@bot.message_handler(content_types=['photo'])
def handle_photo(msg):
    try:
        bot.send_chat_action(msg.chat.id, 'typing')
        file_info = bot.get_file(msg.photo[-1].file_id)
        file_data = bot.download_file(file_info.file_path)

        pil_image = Image.open(BytesIO(file_data))
        market = detect_market_from_image(pil_image)
        result = analyze_indicators()

        final_signal = result["signal"]
        confirmed = result["confirmed"]
        counts = {"buy": result["buy"], "sell": result["sell"]}
        confidence = int((confirmed / 7) * 100)
        timeframe = "1M"
        timestamp = datetime.utcnow().strftime("%H:%M UTC")

        # === YOUR CUSTOM MESSAGE FORMAT ===
        if final_signal in ("BUY", "SELL"):
            emoji = "✅" if final_signal == "BUY" else "❌"
            text = (
                f"🤖 *O D O G W U  F X* 🤖\n"
                f"*ENTER THE MARKET NOW* ⚡️\n\n"
                f"📈 *SIGNAL ALERT*\n"
                f"🏷 *Market:* {market}\n"
                f"🧭 *Direction:* {final_signal} {emoji}\n"
                f"📊 *Confirmed by:* {confirmed}/7 Indicators\n"
                f"💪 *Confidence:* {confidence}%\n"
                f"⏱ *Timeframe:* {timeframe}\n"
                f"🕒 *Sent:* {timestamp}"
            )
        else:
            text = (
                f"🤖 *O D O G W U  F X* 🤖\n"
                f"*ENTER THE MARKET NOW* ⚡️\n\n"
                f"ℹ️ *No Clear Signal*\n"
                f"🏷 *Market:* {market}\n"
                f"📊 BUY: {counts['buy']}  SELL: {counts['sell']}\n"
                f"⚙️ Need 4 or more indicators to agree before sending a signal."
            )

        bot.send_message(msg.chat.id, text, parse_mode="Markdown")

    except Exception as e:
        traceback.print_exc()
        bot.reply_to(msg, "⚠️ Error analyzing your image. Please try again.")

# --- FALLBACK ---
@bot.message_handler(func=lambda msg: True)
def fallback(msg):
    bot.reply_to(msg, "📸 Send a TradingView screenshot to get signals instantly.")

# --- AUTO-RESTART LOOP ---
while True:
    try:
        print("🚀 ODOGWU FX bot running…")
        bot.polling(none_stop=True, timeout=10, long_polling_timeout=5)
    except Exception as e:
        print("❌ Error:", e)
        traceback.print_exc()
        time.sleep(3)
        print("🔁 Restarting bot…")
        os.execv(__file__, ['python'] + [__file__])