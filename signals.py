import yfinance as yf
import pandas as pd
import os
from datetime import datetime

SYMBOL = "GC=F"
LOG_FILE = "signals_log.csv"

def get_data():
    df = yf.download(SYMBOL, period="60d", interval="1h", progress=False)
    if df.empty:
        raise RuntimeError("yfinance لم يُرجع بيانات")
    if isinstance(df.columns, pd.MultiIndex):
        df = df.droplevel(1, axis=1)
    return df.dropna()

def news_agent(df):
    return "NEUTRAL", "لم يُربط مصدر الأخبار بعد"

def market_agent(df):
    ma20 = df["Close"].rolling(20).mean().iloc[-1]
    ma50 = df["Close"].rolling(50).mean().iloc[-1]
    if ma20 > ma50:
        return "UP", f"MA20 ({ma20:.2f}) فوق MA50 ({ma50:.2f})"
    if ma20 < ma50:
        return "DOWN", f"MA20 ({ma20:.2f}) تحت MA50 ({ma50:.2f})"
    return "NEUTRAL", "المتوسطان متساويان تقريباً"

def trend_agent(df):
    change = df["Close"].iloc[-1] - df["Close"].iloc[-6]
    if change > 0:
        return "UP", f"الزخم الأخير +{change:.2f}"
    if change < 0:
        return "DOWN", f"الزخم الأخير {change:.2f}"
    return "NEUTRAL", "لا زخم واضح"

def risk_manager(votes, price):
    directions = [v for v, _ in votes if v != "NEUTRAL"]
    if len(directions) < 2:
        return "NO_TRADE", "أقل من صوتين واضحين"
    if len(set(directions)) > 1:
        return "NO_TRADE", "الوكلاء مختلفون"
    side = directions[0]
    stop = price * (0.99 if side == "UP" else 1.01)
    return side, f"اتفاق على {side} | السعر {price:.2f} | وقف تجريبي {stop:.2f}"

def run_once():
    df = get_data()
    price = df["Close"].iloc[-1]
    votes = [news_agent(df), market_agent(df), trend_agent(df)]
    decision, reason = risk_manager(votes, price)

    row = {
        "time": datetime.utcnow().isoformat(),
        "price": round(float(price), 2),
        "news": votes[0][0], "market": votes[1][0], "trend": votes[2][0],
        "decision": decision, "reason": reason,
    }
    pd.DataFrame([row]).to_csv(LOG_FILE, mode="a", index=False,
                               header=not os.path.exists(LOG_FILE))
    print(row)

run_once()
