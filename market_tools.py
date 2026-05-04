"""
FinSage — Market Tools Module
Live Indian market indices + top stock data with mini chart history via yfinance.
"""
from typing import Dict, Optional, Any, List
from datetime import datetime

try:
    import yfinance as yf
    YF_AVAILABLE = True
except ImportError:
    YF_AVAILABLE = False

INDEX_TICKERS = {
    "nifty50": {"ticker": "^NSEI", "name": "Nifty 50"},
    "sensex": {"ticker": "^BSESN", "name": "BSE Sensex"},
    "niftybank": {"ticker": "^NSEBANK", "name": "Nifty Bank"},
    "niftyit": {"ticker": "^CNXIT", "name": "Nifty IT"},
}

TOP_STOCKS = [
    {"ticker": "RELIANCE.NS", "name": "Reliance Industries", "sector": "Energy"},
    {"ticker": "TCS.NS", "name": "Tata Consultancy", "sector": "IT"},
    {"ticker": "HDFCBANK.NS", "name": "HDFC Bank", "sector": "Banking"},
    {"ticker": "INFY.NS", "name": "Infosys", "sector": "IT"},
    {"ticker": "ICICIBANK.NS", "name": "ICICI Bank", "sector": "Banking"},
    {"ticker": "HINDUNILVR.NS", "name": "Hindustan Unilever", "sector": "FMCG"},
    {"ticker": "BHARTIARTL.NS", "name": "Bharti Airtel", "sector": "Telecom"},
    {"ticker": "ITC.NS", "name": "ITC Limited", "sector": "FMCG"},
]


def get_market_index(ticker_key: str = "nifty50") -> Optional[Dict[str, Any]]:
    if not YF_AVAILABLE:
        return None
    key = ticker_key.lower().replace(" ", "").replace("_", "")
    info = INDEX_TICKERS.get(key)
    if not info:
        for k, v in INDEX_TICKERS.items():
            if key in k:
                info = v
                break
    if not info:
        return None
    try:
        ticker = yf.Ticker(info["ticker"])
        hist = ticker.history(period="5d")
        if hist.empty:
            return None
        current = float(hist["Close"].iloc[-1])
        prev = float(hist["Close"].iloc[-2]) if len(hist) > 1 else current
        change = current - prev
        change_pct = (change / prev * 100) if prev != 0 else 0
        hist_1y = ticker.history(period="1y")
        high_52w = float(hist_1y["High"].max()) if not hist_1y.empty else current
        low_52w = float(hist_1y["Low"].min()) if not hist_1y.empty else current
        return {
            "name": info["name"], "ticker": info["ticker"],
            "current_price": round(current, 2), "change": round(change, 2),
            "change_pct": round(change_pct, 2),
            "high_52w": round(high_52w, 2), "low_52w": round(low_52w, 2),
        }
    except Exception as e:
        print(f"[ERROR] Index fetch failed for {ticker_key}: {e}")
        return None


def get_stock_data(ticker_str: str, period: str = "1mo") -> Optional[Dict[str, Any]]:
    """Fetch stock price + mini chart history."""
    if not YF_AVAILABLE:
        return None
    try:
        ticker = yf.Ticker(ticker_str)
        hist = ticker.history(period=period)
        if hist.empty or len(hist) < 2:
            return None
        current = float(hist["Close"].iloc[-1])
        prev = float(hist["Close"].iloc[-2])
        change = current - prev
        change_pct = (change / prev * 100) if prev != 0 else 0
        # Chart data: list of closing prices
        chart_data = [round(float(x), 2) for x in hist["Close"].values]
        dates = [d.strftime("%Y-%m-%d") for d in hist.index]
        return {
            "ticker": ticker_str, "current_price": round(current, 2),
            "change": round(change, 2), "change_pct": round(change_pct, 2),
            "chart_prices": chart_data, "chart_dates": dates,
            "open": round(float(hist["Open"].iloc[-1]), 2),
            "high": round(float(hist["High"].iloc[-1]), 2),
            "low": round(float(hist["Low"].iloc[-1]), 2),
            "volume": int(hist["Volume"].iloc[-1]),
        }
    except Exception as e:
        print(f"[ERROR] Stock fetch failed for {ticker_str}: {e}")
        return None


def get_top_stocks(count: int = 5) -> List[Dict[str, Any]]:
    """Fetch live data + chart for top Indian stocks."""
    results = []
    for stock in TOP_STOCKS[:count]:
        data = get_stock_data(stock["ticker"], period="1mo")
        if data:
            data["name"] = stock["name"]
            data["sector"] = stock["sector"]
            results.append(data)
    return results


def get_market_context() -> Dict[str, Any]:
    indices = {}
    for key in ["nifty50", "sensex", "niftybank", "niftyit"]:
        data = get_market_index(key)
        if data:
            indices[key] = data

    outlook = "Data unavailable"
    sentiment = "neutral"

    if indices:
        changes = [v["change_pct"] for v in indices.values()]
        avg_change = sum(changes) / len(changes) if changes else 0
        if avg_change > 1.0:
            sentiment = "bullish"
            outlook = "Markets are showing strong positive momentum. Broad-based buying across indices."
        elif avg_change > 0.2:
            sentiment = "mildly_bullish"
            outlook = "Markets are mildly positive. Cautious optimism prevails."
        elif avg_change > -0.2:
            sentiment = "neutral"
            outlook = "Markets are trading flat with a mixed bias. Wait-and-watch mode."
        elif avg_change > -1.0:
            sentiment = "mildly_bearish"
            outlook = "Markets are under mild pressure. Selective profit-booking observed."
        else:
            sentiment = "bearish"
            outlook = "Markets are under significant selling pressure. Risk-off sentiment prevails."
        nifty = indices.get("nifty50")
        if nifty:
            pct_from_high = ((nifty["high_52w"] - nifty["current_price"]) / nifty["high_52w"]) * 100
            if pct_from_high < 2:
                outlook += " Nifty 50 is trading near its 52-week high."
            elif pct_from_high > 15:
                outlook += " Nifty 50 is significantly below its 52-week high — potential value zone."

    return {
        "indices": indices, "outlook": outlook, "sentiment": sentiment,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M IST"),
    }
