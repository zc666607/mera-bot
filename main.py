import os
import threading
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

# --- RENDER KE LIYE WEB SERVER ---
app = Flask(__name__)
@app.route('/')
def home():
    return "Bot is Alive!"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_web, daemon=True).start()
# --------------------------------

BOT_TOKEN = "9002811254:AAEWnS7RpEl2cplncfGcc
bHe8q9QNarjkU"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Bot Chal Raha Hai Captain! 🔥")

async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Mil Gaya Captain! " + update.message.text)

if __name__ == "__main__":
    app_bot = ApplicationBuilder().token(BOT_TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply))
    print("Bot Started...")
    app_bot.run_polling()