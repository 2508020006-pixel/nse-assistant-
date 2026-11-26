import pandas as pd
import yfinance as yf

DEFAULT_WATCHLIST = ["RELIANCE", "TCS", "HDFCBANK", "INFY", "ITC", "NIFTYBEES"]


def load(symbol: str, period: str = "2y") -> pd.DataFrame:
    """Download daily NSE data. Pass 'RELIANCE' (adds .NS) or an index like '^NSEI'."""
    ticker = symbol if symbol.startswith("^") or symbol.endswith(".NS") else f"{symbol}.NS"
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna()


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    c = df["Close"]
    df["SMA50"] = c.rolling(50).mean()
    df["SMA200"] = c.rolling(200).mean()
    delta = c.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    df["RSI"] = 100 - 100 / (1 + gain / loss)
    ema12, ema26 = c.ewm(span=12, adjust=False).mean(), c.ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_SIGNAL"] = df["MACD"].ewm(span=9, adjust=False).mean()
    return df


def get_signal(df: pd.DataFrame):
    """Returns (label, score, reasons). Educational trend read, NOT advice."""
    r = df.iloc[-1]
    score, reasons = 0, []

    def add(cond, pts, text):
        nonlocal score
        score += pts if cond else -pts
        reasons.append(("+ " if cond else "- ") + text)

    add(r.Close > r.SMA200, 1, "Price above 200-day average (long-term uptrend)"
        if r.Close > r.SMA200 else "Price below 200-day average (long-term downtrend)")
    add(r.SMA50 > r.SMA200, 1, "50-day above 200-day average"
        if r.SMA50 > r.SMA200 else "50-day below 200-day average")
    add(r.MACD > r.MACD_SIGNAL, 1, "MACD momentum rising"
        if r.MACD > r.MACD_SIGNAL else "MACD momentum falling")
    if r.RSI < 30:
        score += 1
        reasons.append("+ RSI < 30: oversold, bounce possible")
    elif r.RSI > 70:
        score -= 1
        reasons.append("- RSI > 70: overbought, pullback risk")
    else:
        reasons.append(f"= RSI {r.RSI:.0f}: neutral zone")

    label = "BULLISH LEAN" if score >= 2 else "BEARISH LEAN" if score <= -2 else "NEUTRAL"
    return label, score, reasons


def position_size(capital, risk_pct, entry, stop):
    """Shares to buy so that hitting the stop loses only risk_pct of capital."""
    risk_amt = capital * risk_pct / 100
    per_share = entry - stop
    if per_share <= 0:
        return 0, 0.0
    qty = int(risk_amt // per_share)
    return qty, qty * entry
