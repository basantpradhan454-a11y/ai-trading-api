import feedparser, re
from datetime import datetime

POSITIVE = ["surge","rally","bull","gain","rise","up","growth","adoption","approved","launch","partnership","record","high","jump","soar","recover","positive","strong","institutional","invest","breakout","uptrend"]
NEGATIVE = ["crash","bear","drop","loss","fall","ban","hack","fail","sell","dump","plunge","decline","risk","fear","collapse","bankrupt","fraud","scam","warning","concern","lawsuit","down","bearish","downtrend"]

FEEDS = [
    "https://feeds.feedburner.com/CoinDesk",
    "https://cointelegraph.com/rss",
    "https://www.newsbtc.com/feed/",
    "https://cryptopotato.com/feed/",
]

def impact_score(text: str):
    t = text.lower()
    pos = sum(1 for w in POSITIVE if w in t)
    neg = sum(1 for w in NEGATIVE if w in t)
    score = round(max(-5.0, min(5.0, (pos - neg) * 1.2)), 1)
    sentiment = "POSITIVE" if score > 0 else "NEGATIVE" if score < 0 else "NEUTRAL"
    return score, sentiment

def clean(text: str, limit=160) -> str:
    t = re.sub(r"<[^>]+>", "", text or "").strip()
    return (t[:limit] + "...") if len(t) > limit else t

def fetch_news():
    items = []
    for url in FEEDS:
        try:
            feed = feedparser.parse(url)
            source = feed.feed.get("title", "Crypto News")
            for e in feed.entries[:4]:
                title = e.get("title", "")
                summary = clean(e.get("summary", e.get("description", "")))
                score, sentiment = impact_score(f"{title} {summary}")
                items.append({
                    "title": title, "summary": summary,
                    "link": e.get("link", ""), "source": source,
                    "published": e.get("published", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")),
                    "impact_score": score, "sentiment": sentiment
                })
        except Exception:
            continue
    items.sort(key=lambda x: abs(x["impact_score"]), reverse=True)
    return items[:15]
