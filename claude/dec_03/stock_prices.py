"""Fake stock price data at 1-minute intervals."""

import hashlib
import random
from datetime import datetime, timedelta


def get_stock_price(ticker: str, minutes: int = 60, end: datetime | None = None) -> list[dict]:
    """Return fake 1-minute prices for `ticker`, oldest first.

    Gives `minutes` points ending at `end` (default: now, rounded down to the minute).
    The same ticker and time window always give the same prices.
    """
    ticker = ticker.upper()
    end = (end or datetime.now()).replace(second=0, microsecond=0)
    start = end - timedelta(minutes=minutes - 1)

    # Stable starting price per ticker, between 20 and 500
    ticker_seed = int(hashlib.sha256(ticker.encode()).hexdigest(), 16)
    price = 20 + ticker_seed % 48000 / 100

    # Random walk seeded by ticker + window start, so results are repeatable
    rng = random.Random(f"{ticker}-{start.isoformat()}")
    data = []
    for i in range(minutes):
        price = max(0.01, price * (1 + rng.gauss(0, 0.001)))
        data.append({
            "ticker": ticker,
            "timestamp": start + timedelta(minutes=i),
            "price": round(price, 2),
        })
    return data


if __name__ == "__main__":
    for point in get_stock_price("AAPL", minutes=5):
        print(point["timestamp"].strftime("%Y-%m-%d %H:%M"), point["ticker"], point["price"])
