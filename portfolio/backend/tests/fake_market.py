"""A stand-in for the price services: fixed answers and no network."""
import time
from datetime import timedelta
from decimal import Decimal

from backend.market import Coin, MarketUnavailable

COINS = {
    "bitcoin": Coin("bitcoin", "BTC", "Bitcoin", price=Decimal(200), rank=1, market_cap=Decimal(4000)),
    "ethereum": Coin("ethereum", "ETH", "Ethereum", price=Decimal(20), rank=2, market_cap=Decimal(2000)),
    "tether": Coin("tether", "USDT", "Tether", price=Decimal(1), rank=3, market_cap=Decimal(1000)),
    "obscure": Coin("obscure", "OBS", "Obscure", price=None, rank=None),
}
STEP = {"1h": 1, "4h": 4, "1d": 24, "3d": 72, "1w": 168}


class FakeProvider:
    def coins(self, ids=None):
        wanted = COINS if ids is None else ids
        return [
            Coin(**{**vars(COINS[i]), "fetched_at": time.time()}) for i in wanted if i in COINS
        ]

    def search(self, query):
        query = query.lower()
        return [c for c in COINS.values() if query in (c.id, c.symbol.lower(), c.name.lower())]

    def candles(self, coin_id, symbol, interval, start):
        """Flat candles at half the current price. Like Binance, none for USDT."""
        coin = COINS.get(coin_id)
        if coin is None or coin.price is None or coin_id == "tether":
            raise MarketUnavailable("Invalid symbol.")
        return [(start + timedelta(hours=STEP[interval] * n), coin.price / 2) for n in range(1000)]


class BrokenProvider:
    """Every service is down."""

    def fail(self, *args, **kwargs):
        raise MarketUnavailable("down")

    coins = search = candles = fail
