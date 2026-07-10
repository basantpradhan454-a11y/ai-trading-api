from datetime import datetime

def generate_report(symbol: str, ta: dict, news: list, strategy: str) -> dict:
    avg_sentiment = sum(n["impact_score"] for n in news) / len(news) if news else 0
    sig = ta["signal"]
    # Thesis
    if sig == "BUY" and avg_sentiment > 0.5: thesis = "STRONGLY BULLISH"
    elif sig == "BUY": thesis = "BULLISH"
    elif sig == "SELL" and avg_sentiment < -0.5: thesis = "STRONGLY BEARISH"
    elif sig == "SELL": thesis = "BEARISH"
    else: thesis = "NEUTRAL"

    entry = ta["price"]
    sl = round(entry * 0.98, 2)
    tp = round(entry * 1.05, 2)
    risk = round(entry - sl, 2)
    reward = round(tp - entry, 2)
    rr = round(reward / risk, 2) if risk > 0 else 0
    pos_size = {"Conservative": "3%", "Aggressive": "5%"}.get(strategy, "4%")

    rsi_val = ta["rsi"]
    if rsi_val < 30: rsi_msg = "Deeply Oversold — High reversal probability"
    elif rsi_val < 40: rsi_msg = "Oversold — Moderate buy signal"
    elif rsi_val > 70: rsi_msg = "Deeply Overbought — High reversal risk"
    elif rsi_val > 60: rsi_msg = "Overbought — Consider taking profits"
    else: rsi_msg = "Neutral zone — No extreme reading"

    macd_msg = "Bullish momentum building" if ta["macd_hist"] > 0 else "Bearish momentum — caution advised"
    ema_cross = "Bullish" if ta["ema_20"] > ta["ema_50"] else "Bearish"
    bb_range = ta["bb_upper"] - ta["bb_lower"]
    bb_pct = ((ta["price"] - ta["bb_lower"]) / bb_range * 100) if bb_range > 0 else 50
    if bb_pct < 20: bb_msg = "Price near lower band — potential bounce zone"
    elif bb_pct > 80: bb_msg = "Price near upper band — potential resistance"
    else: bb_msg = f"Price at {round(bb_pct)}% of Bollinger Band range"

    return {
        "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "symbol": symbol, "strategy": strategy, "thesis": thesis,
        "executive_summary": {
            "overall_sentiment": thesis,
            "signal": sig, "signal_strength": ta["signal_strength"],
            "current_price": ta["price"], "change_24h": ta["change_24h"],
            "key_insight": f"{symbol} shows {ta['signal_strength'].lower()} {sig.lower()} signals. RSI at {rsi_val} — {rsi_msg.split('—')[0].strip()}. News sentiment avg: {round(avg_sentiment,1)}/5."
        },
        "market_pulse": {
            "news_items": news[:10],
            "average_impact": round(avg_sentiment, 2),
            "dominant_sentiment": "BULLISH" if avg_sentiment > 0.5 else "BEARISH" if avg_sentiment < -0.5 else "NEUTRAL"
        },
        "technical_blueprint": {
            "rsi": {"value": rsi_val, "interpretation": rsi_msg},
            "macd": {"value": ta["macd"], "signal": ta["macd_signal"], "histogram": ta["macd_hist"], "interpretation": macd_msg},
            "bollinger": {"upper": ta["bb_upper"], "middle": ta["bb_middle"], "lower": ta["bb_lower"], "interpretation": bb_msg},
            "ema": {"ema_20": ta["ema_20"], "ema_50": ta["ema_50"], "crossover": ema_cross},
            "volume": {"value": ta["volume_24h"]}
        },
        "visual_blueprint": {
            "support_levels": [
                {"level": ta["support_1"], "label": "Support 1 (Key)", "strength": "STRONG"},
                {"level": ta["support_2"], "label": "Support 2 (Secondary)", "strength": "MODERATE"}
            ],
            "resistance_levels": [
                {"level": ta["resistance_1"], "label": "Resistance 1 (Key)", "strength": "STRONG"},
                {"level": ta["resistance_2"], "label": "Resistance 2 (Secondary)", "strength": "MODERATE"}
            ],
            "entry_zone": {"low": round(entry * 0.995, 2), "high": round(entry * 1.005, 2)},
            "ema_levels": [{"level": ta["ema_20"], "label": "EMA 20"}, {"level": ta["ema_50"], "label": "EMA 50"}]
        },
        "actionable_thesis": {
            "recommendation": sig, "entry_price": entry,
            "stop_loss": sl, "take_profit": tp,
            "risk_reward": f"1:{rr}", "position_size": pos_size,
            "reasoning": [
                f"RSI({rsi_val}) — {rsi_msg}",
                f"MACD Histogram({ta['macd_hist']}) — {macd_msg}",
                f"EMA Cross: EMA20 {'above' if ta['ema_20'] > ta['ema_50'] else 'below'} EMA50 — {ema_cross} trend",
                f"Bollinger Bands — {bb_msg}",
                f"News Sentiment avg {round(avg_sentiment,1)}/5 — {'Supports trade thesis' if (thesis in ['BULLISH','STRONGLY BULLISH'] and avg_sentiment > 0) or (thesis in ['BEARISH','STRONGLY BEARISH'] and avg_sentiment < 0) else 'Mixed signals — trade with caution'}"
            ],
            "risk_note": "Not financial advice. Always use proper risk management. Never risk more than you can afford to lose."
        },
        "chart_data": ta.get("chart_data", [])
    }
