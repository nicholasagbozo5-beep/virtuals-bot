import os
import io
import threading
import google.generativeai as genai
from PIL import Image
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ["BOT_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_KEY"]
GEMINI_MODEL = "gemini-3.8-flash"

genai.configure(api_key=GEMINI_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)

ANALYSIS_PROMPT = """You are a professional betting odds analyst.
The image is a screenshot from a virtual sports betting app.

STRICT RULES:
- NEVER predict or hint at a likely winner. Virtuals outcomes are decided by a
  random number generator and cannot be predicted by anyone.
- Use PLAIN TEXT only (no * or # symbols).

If the image shows a match with odds, do exactly this:
1. Read every outcome and its odds exactly as displayed.
2. Implied % = (1 / odds) x 100, rounded to 1 decimal.
3. Total % = sum of all implied %.
4. Bookmaker margin = Total % minus 100.
5. True % = (Implied % / Total %) x 100.
6. EV per 100 staked = (True % x odds) - 100.

Output format:
ODDS ANALYSIS
Outcome | Odds | Implied % | True % | EV per 100
(one line per outcome)

Bookmaker margin: X%
Expected loss: about X per 100 staked, on every outcome.
Remember: results are RNG. No one can predict them.

If the image is a BET SLIP: list each selection, odds, total odds, stake and
potential winnings, then add the same RNG warning.
If the image is not a betting screenshot, reply only:
"Please send a screenshot of a virtuals match or a bet slip.\""""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Send me a screenshot of a virtuals match or bet slip.\n\n"
        "I read the odds, calculate the REAL probabilities, expose the "
        "bookmaker's margin, and show your expected loss.\n\n"
        "⚠️ I never predict winners — virtuals are pure RNG."
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print("📩 Photo received. Analyzing...")
    msg = await update.message.reply_text("🔍 Analyzing your screenshot...")
    try:
        file = await update.message.photo[-1].get_file()
        img = Image.open(io.BytesIO(await file.download_as_bytearray()))
        response = model.generate_content(
            [ANALYSIS_PROMPT, img],
            request_options={"timeout": 120},
        )
        await msg.edit_text(response.text[:4000])
        print("✅ Analysis delivered.")
    except Exception as e:
        print(f"❌ Error: {e}")
        await msg.edit_text(f"❌ Something went wrong:\n{e}")

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📷 I only read screenshots! Send me a photo of a virtuals match or bet slip."
    )

def run_bot():
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .connect_timeout(60)
        .read_timeout(60)
        .write_timeout(60)
        .pool_timeout(60)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("✅ BOT IS RUNNING 24/7")
    app.run_polling()

threading.Thread(target=run_bot, daemon=True).start()

server = Flask(__name__)

@server.route("/")
def home():
    return "✅ Virtuals bot is running 24/7"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    server.run(host="0.0.0.0", port=port)
