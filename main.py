import os, threading, time, requests
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = "9065282371:AAHbs8rAUui22w3_WZWk210WElSCKxSONao"
CHAT_ID = None

app = Flask(__name__)

@app.route('/')
def home():
    return "Full Future Bot Running!"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global CHAT_ID
    CHAT_ID = update.effective_chat.id
    await update.message.reply_text(f"Bot Chal Raha Hai Captain! 🔥\nFull Data Wala Signal Aayega!\nFunding + OI + Liq + OrderBook + RSI + EMA + Volume")

def calc_rsi(closes, period=14):
    gains = 0
    losses = 0
    for i in range(1, period+1):
        diff = closes[-i] - closes[-i-1]
        if diff > 0: gains += diff
        else: losses += -diff
    if losses == 0: return 100
    rs = gains / losses
    return 100 - (100 / (1 + rs))

def calc_ema(closes, period):
    # Simple EMA
    k = 2 / (period + 1)
    ema = closes[0]
    for price in closes[1:]:
        ema = price * k + ema * (1 - k)
    return ema

def get_all_data():
    try:
        # 1. Klines 15M - Price + Volume + EMA + RSI
        url = "https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=15m&limit=100"
        data = requests.get(url, timeout=10).json()
        closes = [float(x[4]) for x in data]
        volumes = [float(x[5]) for x in data]
        price = closes[-1]
        prev = closes[-2]
        ema50 = calc_ema(closes, 50)
        ema200 = calc_ema(closes, 200) if len(closes) >= 200 else calc_ema(closes, 50)
        rsi = calc_rsi(closes)
        vol_now = volumes[-1]
        vol_avg = sum(volumes[-20:]) / 20
        vol_status = "HIGH 🔥" if vol_now > vol_avg * 1.5 else "Normal"

        # 2. Funding Rate
        f = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT", timeout=10).json()
        funding = float(f['lastFundingRate']) * 100

        # 3. Open Interest
        oi_data = requests.get("https://fapi.binance.com/fapi/v1/openInterest?symbol=BTCUSDT", timeout=10).json()
        oi = float(oi_data['openInterest'])

        # 4. Liquidation Data - Last 1 Hour
        liq = requests.get("https://fapi.binance.com/fapi/v1/allForceOrders?symbol=BTCUSDT&limit=50", timeout=10).json()
        liq_long = sum(float(x['origQty']) for x in liq if x['side'] == 'SELL')
        liq_short = sum(float(x['origQty']) for x in liq if x['side'] == 'BUY')
        liq_total = liq_long + liq_short

        # 5. Order Book
        book = requests.get("https://fapi.binance.com/fapi/v1/depth?symbol=BTCUSDT&limit=20", timeout=10).json()
        bids = sum(float(x[1]) for x in book['bids'])
        asks = sum(float(x[1]) for x in book['asks'])
        book_ratio = bids / asks if asks != 0 else 0
        book_status = "BUYERS STRONG 🟢" if book_ratio > 1.2 else "SELLERS STRONG 🔴" if book_ratio < 0.8 else "BALANCED ⚖️"

        # 6. Long Short Ratio
        try:
            ls = requests.get("https://fapi.binance.com/futures/data/globalLongShortAccountRatio?symbol=BTCUSDT&period=15m&limit=1", timeout=10).json()
            ls_ratio = float(ls[0]['longShortRatio'])
        except:
            ls_ratio = 0

        return {
            "price": price, "prev": prev, "ema50": ema50, "ema200": ema200,
            "rsi": rsi, "vol_now": vol_now, "vol_avg": vol_avg, "vol_status": vol_status,
            "funding": funding, "oi": oi, "liq_long": liq_long, "liq_short": liq_short,
            "liq_total": liq_total, "bids": bids, "asks": asks, "book_ratio": book_ratio,
            "book_status": book_status, "ls_ratio": ls_ratio
        }
    except Exception as e:
        print(f"Data Error: {e}")
        return None

def get_signal():
    d = get_all_data()
    if not d:
        return None

    # Signal Logic - EMA Cross + Volume + RSI Confirm
    signal_type = None
    if d["price"] > d["ema50"] and d["prev"] < d["ema50"] and d["rsi"] < 70:
        signal_type = "BUY"
    elif d["price"] < d["ema50"] and d["prev"] > d["ema50"] and d["rsi"] > 30:
        signal_type = "SELL"

    if not signal_type:
        return None

    if signal_type == "BUY":
        sl = d["price"] * 0.996
        tp = d["price"] * 1.008
        emoji = "🟢"
    else:
        sl = d["price"] * 1.004
        tp = d["price"] * 0.992
        emoji = "🔴"

    msg = f"""{emoji} {signal_type} 15M FUTURE
BTCUSDT

ENTRY: {d['price']:.2f}
SL: {sl:.2f}
TP: {tp:.2f}

--- INDICATORS ---
RSI (14): {d['rsi']:.1f}
EMA 50: {d['ema50']:.2f}
EMA 200: {d['ema200']:.2f}
Volume: {d['vol_now']:.2f} ({d['vol_status']})
Avg Vol: {d['vol_avg']:.2f}

--- FUTURE DATA ---
Funding Rate: {d['funding']:.4f}%
Open Interest: {d['oi']:,.0f} BTC
Long/Short: {d['ls_ratio']:.2f}

--- LIQUIDATION ---
Total Liq: {d['liq_total']:.2f} BTC
Long Liq: {d['liq_long']:.2f}
Short Liq: {d['liq_short']:.2f}

--- ORDER BOOK ---
{ d['book_status'] }
Bids: {d['bids']:.2f} BTC
Asks: {d['asks']:.2f} BTC
Ratio: {d['book_ratio']:.2f}
"""
    return msg

def signal_loop(bot_app):
    import asyncio
    last_signal = ""
    while True:
        time.sleep(60)
        if CHAT_ID:
            sig = get_signal()
            if sig and sig != last_signal:
                last_signal = sig
                try:
                    asyncio.run_coroutine_threadsafe(bot_app.bot.send_message(chat_id=CHAT_ID, text=sig), asyncio.get_event_loop())
                    print("Signal Bheja!")
                except Exception as e:
                    print(e)
        else:
            print("Wait /start...")

def run_bot():
    app_bot = ApplicationBuilder().token(TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    threading.Thread(target=signal_loop, args=(app_bot,), daemon=True).start()
    app_bot.run_polling()

threading.Thread(target=run_bot, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)