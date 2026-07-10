import ccxt
import pandas as pd
import numpy as np

def calculate_rsi(prices: pd.Series, period: int = 14) -> float:
    delta = prices.diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = -delta.where(delta < 0, 0).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.inf)
    rsi = 100 - (100 / (1 + rs))
    return round(float(rsi.iloc[-1]), 2)

def calculate_macd(prices: pd.Series):
    ema12 = prices.ewm(span=12, adjust=False).mean()
    ema26 = prices.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    hist = macd - signal
    return round(float(macd.iloc[-1]), 4), round(float(signal.iloc[-1]), 4), round(float(hist.iloc[-1]), 4)

def calculate_bollinger(prices: pd.Series, period: int = 20):
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    return round(float((sma + 2*std).iloc[-1]), 2), round(float(sma.iloc[-1]), 2), round(float((sma - 2*std).iloc[-1]), 2)

def find_sr_levels(highs: pd.Series, lows: pd.Series, current: float):
    all_levels = list(highs.tail(60)) + list(lows.tail(60))
    all_levels.sort()
    cluster = (max(all_levels) - min(all_levels)) * 0.015
    merged = []
    for p in all_levels:
        if not any(abs(p - m) < cluster for m in merged):
            merged.append(round(p, 2))
    supports = sorted([l for l in merged if l < current], reverse=True)
    resistances = sorted([l for l in merged if l > current])
    s1 = supports[0] if len(supports) > 0 else round(current * 0.98, 2)
    s2 = supports[1] if len(supports) > 1 else round(current * 0.96, 2)
    r1 = resistances[0] if len(resistances) > 0 else round(current * 1.02, 2)
    r2 = resistances[1] if len(resistances) > 1 else round(current * 1.04, 2)
    return s1, s2, r1, r2

def get_signal(rsi, macd_hist, ema20, ema50, price, bb_lower, bb_upper):
    score = 0
    if rsi < 35: score += 2
    elif rsi < 45: score += 1
    elif rsi > 65: score -= 2
    elif rsi > 55: score -= 1
    if macd_hist > 0: score += 1
    else: score -= 1
    if ema20 > ema50: score += 1
    else: score -= 1
    if price <= bb_lower * 1.01: score += 1
    elif price >= bb_upper * 0.99: score -= 1
    if score >= 3: return "BUY", "STRONG"
    elif score == 2: return "BUY", "MODERATE"
    elif score == 1: return "BUY", "WEAK"
    elif score <= -3: return "SELL", "STRONG"
    elif score == -2: return "SELL", "MODERATE"
    elif score == -1: return "SELL", "WEAK"
    else: return "HOLD", "NEUTRAL"

def analyze_market(symbol: str) -> dict:
    exchange = ccxt.kraken({"enableRateLimit": True})
    ohlcv = exchange.fetch_ohlcv(symbol, "1d", limit=100)
    df = pd.DataFrame(ohlcv, columns=["ts", "open", "high", "low", "close", "volume"])
    closes = df["close"]
    price = float(closes.iloc[-1])
    prev = float(closes.iloc[-2])
    change_24h = round(((price - prev) / prev) * 100, 2)
    volume_24h = round(float(df["volume"].iloc[-1]), 2)
    rsi = calculate_rsi(closes)
    macd, macd_sig, macd_hist = calculate_macd(closes)
    bb_upper, bb_mid, bb_lower = calculate_bollinger(closes)
    ema20 = round(float(closes.ewm(span=20).mean().iloc[-1]), 2)
    ema50 = round(float(closes.ewm(span=50).mean().iloc[-1]), 2)
    s1, s2, r1, r2 = find_sr_levels(df["high"], df["low"], price)
    signal, strength = get_signal(rsi, macd_hist, ema20, ema50, price, bb_lower, bb_upper)
    chart_data = []
    for _, row in df.tail(30).iterrows():
        chart_data.append({
            "date": pd.Timestamp(row["ts"], unit="ms").strftime("%b %d"),
            "close": round(row["close"], 2),
            "high": round(row["high"], 2),
            "low": round(row["low"], 2),
            "volume": round(row["volume"], 2)
        })
    return {
        "price": round(price, 2), "change_24h": change_24h, "volume_24h": volume_24h,
        "rsi": rsi, "macd": macd, "macd_signal": macd_sig, "macd_hist": macd_hist,
        "ema_20": ema20, "ema_50": ema50,
        "bb_upper": bb_upper, "bb_middle": bb_mid, "bb_lower": bb_lower,
        "support_1": s1, "support_2": s2, "resistance_1": r1, "resistance_2": r2,
        "signal": signal, "signal_strength": strength, "chart_data": chart_data
    }
