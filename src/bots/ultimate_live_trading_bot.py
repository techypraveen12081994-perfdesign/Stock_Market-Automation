#!/usr/bin/env python3

"""
===========================================================
ULTIMATE AI SCALPING ENGINE
===========================================================

FEATURES
--------
✅ Multi Stock Trading
✅ NIFTY Trend Filter
✅ BANKNIFTY Trend Filter
✅ VWAP + RSI + ATR + Supertrend
✅ ADX Trend Strength
✅ Volume Spike Detection
✅ Opening Range Breakout
✅ Dynamic Risk Management
✅ Trailing Stoploss
✅ Cooldown Logic
✅ Time Filter
✅ Momentum Candle Detection
✅ Paper Trading Engine
✅ Real-Time AngelOne Websocket

===========================================================
"""

# =========================================================
# IMPORTS
# =========================================================

import os
import time
import requests
import pyotp
import pandas as pd
import pandas_ta as ta

from datetime import datetime
from collections import defaultdict

from dotenv import load_dotenv

from SmartApi import SmartConnect
from SmartApi.smartWebSocketV2 import SmartWebSocketV2

# =========================================================
# LOAD ENV
# =========================================================

load_dotenv()

API_KEY = os.getenv("ANGEL_API_KEY")
CLIENT_CODE = os.getenv("ANGEL_CLIENT_ID")
PIN = os.getenv("ANGEL_PIN")
TOTP_SECRET = os.getenv("ANGEL_TOTP_SECRET")

# =========================================================
# SETTINGS
# =========================================================

PAPER_TRADING = True

CAPITAL = 100000

RISK_PER_TRADE = 0.01

MAX_OPEN_TRADES = 5

# =========================================================
# GLOBALS
# =========================================================

instrument_df = None

WATCHLIST = {}

TOKEN_TO_SYMBOL = {}

tick_store = defaultdict(list)

candles = defaultdict(list)

opening_range = {}

open_positions = {}

trade_history = []

cooldown_tracker = {}

daily_pnl = 0

market_trend = "SIDEWAYS"

# =========================================================
# LOGIN
# =========================================================

print("\n⚡ Connecting To AngelOne...")

smartApi = SmartConnect(api_key=API_KEY)

totp = pyotp.TOTP(TOTP_SECRET).now()

session = smartApi.generateSession(
    CLIENT_CODE,
    PIN,
    totp
)

authToken = session['data']['jwtToken']

feedToken = smartApi.getfeedToken()

print("✅ Login Success")

# =========================================================
# LOAD INSTRUMENT MASTER
# =========================================================

def load_instruments():

    global instrument_df

    print("\n📥 Downloading Instrument Master...")

    url = (
        "https://margincalculator.angelbroking.com/"
        "OpenAPI_File/files/OpenAPIScripMaster.json"
    )

    data = requests.get(url).json()

    instrument_df = pd.DataFrame(data)

    print(f"✅ Loaded {len(instrument_df)} instruments")

# =========================================================
# WATCHLIST
# =========================================================

def build_watchlist():

    global WATCHLIST
    global TOKEN_TO_SYMBOL

    symbols = [

        # HIGH QUALITY STOCKS

        "RELIANCE-EQ",
        "HDFCBANK-EQ",
        "ICICIBANK-EQ",
        "SBIN-EQ",
        "AXISBANK-EQ",

        "INFY-EQ",
        "TCS-EQ",

        "TATAMOTORS-EQ",

        # INDEX

        "NIFTY",
        "BANKNIFTY"
    ]

    WATCHLIST = {}

    for symbol in symbols:

        match = instrument_df[
            instrument_df["symbol"] == symbol
        ]

        if len(match) == 0:
            continue

        row = match.iloc[0]

        WATCHLIST[symbol] = str(row["token"])

    TOKEN_TO_SYMBOL = {
        v: k for k, v in WATCHLIST.items()
    }

    print("\n✅ WATCHLIST READY")

    for s in WATCHLIST:
        print("•", s)

# =========================================================
# INDICATORS
# =========================================================

def calculate_indicators(df):

    if len(df) < 20:
        return df

    df["VWAP"] = ta.vwap(
        df["high"],
        df["low"],
        df["close"],
        df["volume"]
    )

    df["RSI"] = ta.rsi(
        df["close"],
        length=14
    )

    st = ta.supertrend(
        df["high"],
        df["low"],
        df["close"],
        length=10,
        multiplier=3
    )

    df["SUPERT"] = st.iloc[:, 0]

    df["ATR"] = ta.atr(
        df["high"],
        df["low"],
        df["close"],
        length=14
    )

    adx = ta.adx(
        df["high"],
        df["low"],
        df["close"]
    )

    df["ADX"] = adx["ADX_14"]

    return df

# =========================================================
# BUILD CANDLE
# =========================================================

def build_candle(symbol):

    ticks = tick_store[symbol]

    if len(ticks) < 2:
        return

    df = pd.DataFrame(ticks)

    df["minute"] = df["time"].dt.floor("1min")

    grouped = df.groupby("minute")

    latest_minute = list(grouped.groups.keys())[-1]

    candle_df = grouped.get_group(latest_minute)

    start_vol = candle_df.iloc[0]["volume"]
    end_vol = candle_df.iloc[-1]["volume"]

    actual_volume = max(0, end_vol - start_vol)

    candle = {

        "time": latest_minute,

        "open": candle_df.iloc[0]["ltp"],

        "high": candle_df["ltp"].max(),

        "low": candle_df["ltp"].min(),

        "close": candle_df.iloc[-1]["ltp"],

        "volume": actual_volume
    }

    if candles[symbol]:

        if candles[symbol][-1]["time"] == latest_minute:

            candles[symbol][-1] = candle
            return

    candles[symbol].append(candle)

    candles[symbol] = candles[symbol][-100:]

# =========================================================
# OPENING RANGE
# =========================================================

def update_opening_range(symbol):

    if symbol in opening_range:
        return

    if len(candles[symbol]) < 5:
        return

    first_5 = candles[symbol][:5]

    high = max(x["high"] for x in first_5)

    low = min(x["low"] for x in first_5)

    opening_range[symbol] = {
        "high": high,
        "low": low
    }

# =========================================================
# MARKET TREND
# =========================================================

def update_market_trend():

    global market_trend

    symbol = "BANKNIFTY"

    if len(candles[symbol]) < 20:
        return

    df = pd.DataFrame(candles[symbol])

    df = calculate_indicators(df)

    latest = df.iloc[-1]

    if pd.isna(latest["VWAP"]):
        return

    bullish = 0

    if latest["close"] > latest["VWAP"]:
        bullish += 1

    if latest["RSI"] > 55:
        bullish += 1

    if latest["close"] > latest["SUPERT"]:
        bullish += 1

    if bullish >= 2:

        market_trend = "BULLISH"

    else:

        market_trend = "BEARISH"

# =========================================================
# TIME FILTER
# =========================================================

def valid_trading_time():

    now = datetime.now()

    current = now.hour * 60 + now.minute

    start = 9 * 60 + 20

    end = 14 * 60 + 45

    lunch_start = 11 * 60 + 30

    lunch_end = 13 * 60 + 15

    if current < start:
        return False

    if current > end:
        return False

    if lunch_start <= current <= lunch_end:
        return False

    return True

# =========================================================
# COOLDOWN
# =========================================================

def in_cooldown(symbol):

    if symbol not in cooldown_tracker:
        return False

    return datetime.now() < cooldown_tracker[symbol]

# =========================================================
# SIGNAL ENGINE
# =========================================================

def generate_signal(symbol):

    if symbol in ["NIFTY", "BANKNIFTY"]:
        return None

    if len(candles[symbol]) < 20:
        return None

    if symbol in open_positions:
        return None

    if in_cooldown(symbol):
        return None

    if not valid_trading_time():
        return None

    update_market_trend()

    if market_trend != "BULLISH":
        return None

    df = pd.DataFrame(candles[symbol])

    df = calculate_indicators(df)

    latest = df.iloc[-1]

    required = [
        "VWAP",
        "RSI",
        "SUPERT",
        "ATR",
        "ADX"
    ]

    for col in required:

        if pd.isna(latest[col]):
            return None

    if latest["ADX"] < 20:
        return None

    score = 0

    reasons = []

    # ORB

    if symbol in opening_range:

        if latest["close"] > opening_range[symbol]["high"]:

            score += 25
            reasons.append("ORB")

    # VWAP

    if latest["close"] > latest["VWAP"]:

        score += 20
        reasons.append("VWAP")

    # RSI

    if 55 < latest["RSI"] < 72:

        score += 15
        reasons.append("RSI")

    # SUPERTREND

    if latest["close"] > latest["SUPERT"]:

        score += 20
        reasons.append("SUPERT")

    # VOLUME

    avg_vol = df["volume"].tail(20).mean()

    if avg_vol > 0:

        if latest["volume"] > avg_vol * 1.5:

            score += 20
            reasons.append("VOL")

    # MOMENTUM CANDLE

    candle_size = abs(
        latest["close"] - latest["open"]
    )

    if candle_size > latest["ATR"] * 0.3:

        score += 10
        reasons.append("MOMO")

    print(
        f"{symbol} | "
        f"Trend={market_trend} | "
        f"ADX={latest['ADX']:.2f} | "
        f"Score={score} | "
        f"Reasons={','.join(reasons)}"
    )

    if score >= 50:

        return {

            "symbol": symbol,

            "price": latest["close"],

            "atr": latest["ATR"],

            "score": score,

            "reasons": reasons
        }

    return None

# =========================================================
# POSITION SIZE
# =========================================================

def calculate_qty(price, atr):

    risk_amount = CAPITAL * RISK_PER_TRADE

    stop_distance = atr * 1.5

    qty = int(risk_amount / stop_distance)

    max_qty = int(
        (CAPITAL * 0.2) / price
    )

    return max(1, min(qty, max_qty))

# =========================================================
# PLACE TRADE
# =========================================================

def place_trade(signal):

    symbol = signal["symbol"]

    price = signal["price"]

    atr = signal["atr"]

    qty = calculate_qty(price, atr)

    rr = 4 if signal["score"] >= 70 else 3

    sl = price - (atr * 1.5)

    target = price + (atr * rr)

    trade = {

        "symbol": symbol,

        "entry": price,

        "qty": qty,

        "sl": sl,

        "target": target,

        "highest": price,

        "status": "OPEN"
    }

    open_positions[symbol] = trade

    print("\n🚀 NEW TRADE")
    print("=" * 60)

    print(f"Symbol   : {symbol}")
    print(f"Entry    : ₹{price:.2f}")
    print(f"SL       : ₹{sl:.2f}")
    print(f"Target   : ₹{target:.2f}")
    print(f"Qty      : {qty}")
    print(f"Score    : {signal['score']}")
    print(f"Reasons  : {signal['reasons']}")

# =========================================================
# MANAGE POSITIONS
# =========================================================

def manage_positions():

    global daily_pnl

    for symbol in list(open_positions.keys()):

        if not candles[symbol]:
            continue

        trade = open_positions[symbol]

        latest_price = candles[symbol][-1]["close"]

        if latest_price > trade["highest"]:

            trade["highest"] = latest_price

        move = (
            trade["highest"] -
            trade["entry"]
        )

        if move > 0:

            trailing_sl = (
                trade["entry"] +
                move * 0.5
            )

            trade["sl"] = max(
                trade["sl"],
                trailing_sl
            )

        pnl = (
            latest_price -
            trade["entry"]
        ) * trade["qty"]

        # TARGET

        if latest_price >= trade["target"]:

            print(f"\n🎯 TARGET HIT: {symbol}")

            trade["status"] = "TARGET"

            daily_pnl += pnl

            trade_history.append(trade)

            del open_positions[symbol]

        # STOPLOSS

        elif latest_price <= trade["sl"]:

            print(f"\n🛑 SL HIT: {symbol}")

            trade["status"] = "SL"

            cooldown_tracker[symbol] = (
                datetime.now() +
                pd.Timedelta(minutes=15)
            )

            daily_pnl += pnl

            trade_history.append(trade)

            del open_positions[symbol]

# =========================================================
# WEBSOCKET
# =========================================================

sws = SmartWebSocketV2(
    authToken,
    API_KEY,
    CLIENT_CODE,
    feedToken
)

# =========================================================
# LIVE DATA
# =========================================================

def on_data(wsapp, message):

    try:

        token = message.get("token")

        symbol = TOKEN_TO_SYMBOL.get(token)

        if not symbol:
            return

        ltp_raw = message.get(
            "last_traded_price"
        )

        if not ltp_raw:
            return

        ltp = float(ltp_raw) / 100

        volume = int(
            message.get(
                "volume_trade_for_the_day",
                0
            )
        )

        tick = {

            "time": pd.Timestamp.now(),

            "ltp": ltp,

            "volume": volume
        }

        tick_store[symbol].append(tick)

        if len(tick_store[symbol]) > 1000:

            tick_store[symbol] = (
                tick_store[symbol][-1000:]
            )

        build_candle(symbol)

        update_opening_range(symbol)

        signal = generate_signal(symbol)

        if signal:

            place_trade(signal)

        # MANAGE EVERY 5 SECONDS

        if datetime.now().second % 5 == 0:

            manage_positions()

        # DEBUG PRINT

        if datetime.now().second % 10 == 0:

            print(
                f"{symbol} | "
                f"₹{ltp:.2f} | "
                f"Open={len(open_positions)} | "
                f"PnL=₹{daily_pnl:.2f}"
            )

    except Exception as e:

        print("DATA ERROR:", e)

# =========================================================
# EVENTS
# =========================================================

def on_open(wsapp):

    print("\n✅ WebSocket Connected")

    token_list = [
        {
            "exchangeType": 1,
            "tokens": list(WATCHLIST.values())
        }
    ]

    sws.subscribe(
        "smart_bot",
        3,
        token_list
    )

    print("\n📡 LIVE FEED STARTED")

def on_error(wsapp, error):

    print("❌ ERROR:", error)

def on_close(wsapp):

    print("❌ WebSocket Closed")

# =========================================================
# ASSIGN
# =========================================================

sws.on_open = on_open
sws.on_data = on_data
sws.on_error = on_error
sws.on_close = on_close

# =========================================================
# START
# =========================================================

load_instruments()

build_watchlist()

print("\n🚀 ULTIMATE AI SCALPING ENGINE")
print("=" * 60)

print("\n⚡ STARTING LIVE ENGINE...")

sws.connect()