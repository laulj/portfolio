"""Prices and candles from CoinGecko and Binance.

The server asks for them once and shares the answer between everyone who has the
app open, instead of every browser tab polling the free services. When a service
does not answer, the last known price is used and marked as old.
"""
import logging
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)

TIMEOUT = 10
FRESH_FOR = 60  # seconds a price is shared before it is asked for again
KEEP_FOR = 7 * 24 * 60 * 60  # seconds a price stays usable when a service is down
RETRY_AFTER = 30  # seconds to leave a service alone after it failed
COINS_PER_PAGE = 250  # the most CoinGecko returns in one answer
MAX_CANDLES = 1000  # the most Binance returns in one answer


class MarketUnavailable(Exception):
    """The price service did not answer, or refused."""


@dataclass(frozen=True)
class Coin:
    id: str
    symbol: str
    name: str
    image: str = ""
    price: Decimal | None = None
    rank: int | None = None
    market_cap: Decimal | None = None
    volume_24h: Decimal | None = None
    change_24h: Decimal | None = None
    change_7d: Decimal | None = None
    fetched_at: float = 0.0

    @property
    def is_old(self):
        return time.time() - self.fetched_at > 2 * FRESH_FOR


def decimal_or_none(value):
    try:
        return None if value is None else Decimal(str(value))
    except InvalidOperation:
        return None


class LiveProvider:
    """The real services. Tests and browser tests use a stand-in."""

    coingecko = "https://api.coingecko.com/api/v3"
    # Binance's host for public market data, which needs no account
    binance = "https://data-api.binance.vision/api/v3"

    def get(self, url, **params):
        headers = {"accept": "application/json"}
        key = getattr(settings, "COINGECKO_API_KEY", "")
        if key and url.startswith(self.coingecko):
            headers["x-cg-demo-api-key"] = key
        try:
            response = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as error:
            raise MarketUnavailable(str(error)) from error

    def coins(self, ids=None):
        """The given coins, or the largest ones by market value."""
        params = {
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": COINS_PER_PAGE,
            "price_change_percentage": "24h,7d",
        }
        if ids is not None:
            params["ids"] = ",".join(ids)
        return [
            Coin(
                id=row["id"],
                symbol=row["symbol"].upper(),
                name=row["name"],
                image=row.get("image") or "",
                price=decimal_or_none(row.get("current_price")),
                rank=row.get("market_cap_rank"),
                market_cap=decimal_or_none(row.get("market_cap")),
                volume_24h=decimal_or_none(row.get("total_volume")),
                change_24h=decimal_or_none(row.get("price_change_percentage_24h")),
                change_7d=decimal_or_none(row.get("price_change_percentage_7d_in_currency")),
                fetched_at=time.time(),
            )
            for row in self.get(f"{self.coingecko}/coins/markets", **params)
        ]

    def search(self, query):
        found = self.get(f"{self.coingecko}/search", query=query)["coins"]
        return [
            Coin(id=row["id"], symbol=row["symbol"].upper(), name=row["name"], image=row.get("thumb") or "")
            for row in found
        ]

    def candles(self, coin_id, symbol, interval, start):
        """``[(time, opening price)]`` in US dollars, oldest first."""
        rows = self.get(
            f"{self.binance}/klines",
            symbol=f"{symbol.upper()}USDT",
            interval=interval,
            startTime=int(start.timestamp() * 1000),
            limit=MAX_CANDLES,
        )
        return [(datetime.fromtimestamp(row[0] / 1000, timezone.utc), Decimal(row[1])) for row in rows]


def provider():
    return import_string(settings.MARKET_PROVIDER)()


def _ask(service, call):
    """Ask a service, unless it failed moments ago."""
    resting = f"market:resting:{service}"
    if cache.get(resting):
        raise MarketUnavailable(f"{service} failed moments ago")
    try:
        return call()
    except MarketUnavailable as error:
        logger.warning("%s did not answer: %s", service, error)
        cache.set(resting, True, RETRY_AFTER)
        raise


def _remember(coins):
    for coin in coins:
        cache.set(f"market:coin:{coin.id}", asdict(coin), KEEP_FOR)


def coins_by_id(ids):
    """``{id: Coin}``. A coin nobody could price is missing from the answer."""
    ids = sorted(set(ids))
    known = {
        row["id"]: Coin(**row) for row in cache.get_many([f"market:coin:{i}" for i in ids]).values()
    }
    wanted = [i for i in ids if i not in known or time.time() - known[i].fetched_at > FRESH_FOR]
    for page in range(0, len(wanted), COINS_PER_PAGE):
        some = wanted[page:page + COINS_PER_PAGE]
        try:
            fetched = _ask("coingecko", lambda: provider().coins(some))
        except MarketUnavailable:
            break
        _remember(fetched)
        known.update({coin.id: coin for coin in fetched})
    return known


def top_coins():
    """The largest coins by market value, or the last known list."""
    stored = cache.get("market:top")
    if stored and time.time() - stored["fetched_at"] <= FRESH_FOR:
        return [Coin(**row) for row in stored["coins"]]
    try:
        coins = _ask("coingecko", lambda: provider().coins())
    except MarketUnavailable:
        if not stored:
            raise
        return [Coin(**row) for row in stored["coins"]]
    _remember(coins)
    rows = [asdict(coin) for coin in coins]
    cache.set("market:top", {"fetched_at": time.time(), "coins": rows}, KEEP_FOR)
    return coins


def search(query):
    key = "market:search:" + query.strip().lower().encode().hex()[:200]
    found = cache.get(key)
    if found is None:
        found = [asdict(coin) for coin in _ask("coingecko-search", lambda: provider().search(query))]
        cache.set(key, found, 60 * 60)
    return [Coin(**row) for row in found]


INTERVALS = (
    # (Binance's name, its length). The first one that covers the whole period wins.
    ("1h", timedelta(hours=1)),
    ("4h", timedelta(hours=4)),
    ("1d", timedelta(days=1)),
    ("3d", timedelta(days=3)),
    ("1w", timedelta(weeks=1)),
)


def interval_for(span):
    """The finest candle that still covers ``span`` in a single answer."""
    for name, length in INTERVALS:
        if span < length * (MAX_CANDLES - 1):
            return name, length
    return INTERVALS[-1]


def candles(coin_id, symbol, start, now):
    """``[(time, price)]`` since ``start``, or an empty list when there are none."""
    name, length = interval_for(now - start)
    # Start on a candle so that the first trade falls inside one, and so that
    # everyone asking for the same coin shares the answer
    start = datetime.fromtimestamp(
        start.timestamp() // length.total_seconds() * length.total_seconds(), timezone.utc
    )
    key = f"market:candles:{coin_id}:{name}:{int(start.timestamp())}"
    rows = cache.get(key)
    if rows is None:
        try:
            rows = provider().candles(coin_id, symbol, name, start)
        except MarketUnavailable as error:
            # Often just a coin that Binance does not trade against USDT, so the
            # other coins must not suffer from it
            logger.info("No candles for %s: %s", coin_id, error)
            rows = []
        cache.set(key, rows, 15 * 60 if rows else 5 * 60)
    return rows
