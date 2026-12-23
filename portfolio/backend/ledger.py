"""The money maths: what is held, what it cost and what it earned.

Everything here is plain Python on ``Trade`` values, with no database and no
network, so each rule can be tested on its own.

Average cost is used: every coin of an asset costs the average paid for the coins
still held. Selling does not change that average; it turns part of the profit into
realized profit.
"""
from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

ZERO = Decimal(0)
HUNDRED = Decimal(100)

BUY = "B"
SELL = "S"


@dataclass(frozen=True)
class Trade:
    coin_id: str
    type: str
    quantity: Decimal
    price: Decimal
    time: datetime
    id: int = 0


def in_order(trades):
    """Oldest first, whatever order they were entered in."""
    return sorted(trades, key=lambda trade: (trade.time, trade.id))


@dataclass
class Position:
    """One coin: what is held now, what that cost, and the profit already taken."""

    quantity: Decimal = ZERO
    cost: Decimal = ZERO
    realized: Decimal = ZERO

    @property
    def average_cost(self):
        return self.cost / self.quantity if self.quantity else ZERO

    def apply(self, trade):
        if trade.type == BUY:
            self.quantity += trade.quantity
            self.cost += trade.quantity * trade.price
            return
        # Entry checks refuse a sale of more than is held. Should old data contain
        # one, the part that was never bought is left out instead of guessed at.
        sold = min(trade.quantity, self.quantity)
        cost_of_sold = self.average_cost * sold
        self.realized += sold * trade.price - cost_of_sold
        self.quantity -= sold
        self.cost = self.cost - cost_of_sold if self.quantity else ZERO

    def unrealized(self, price):
        return self.quantity * price - self.cost


def positions(trades):
    """``{coin_id: Position}``, including coins that were sold completely."""
    result = {}
    for trade in in_order(trades):
        result.setdefault(trade.coin_id, Position()).apply(trade)
    return result


def first_shortfall(trades):
    """The first sale of more than was held at that moment, or None."""
    held = {}
    for trade in in_order(trades):
        change = trade.quantity if trade.type == BUY else -trade.quantity
        held[trade.coin_id] = held.get(trade.coin_id, ZERO) + change
        if held[trade.coin_id] < 0:
            return trade
    return None


def percent(profit, cost):
    """Profit as a percentage of what was paid, or None when nothing was paid."""
    return profit / cost * HUNDRED if cost else None


@dataclass(frozen=True)
class Point:
    """At one moment: what the holdings were worth, and what they had cost."""

    time: datetime
    value: Decimal
    cost: Decimal


def net_worth_history(trades, candles, now=None, prices=None):
    """A ``Point`` per candle from the first trade until ``now``.

    ``candles`` holds ``[(time, price)]`` per coin, oldest first. A coin without
    candles is valued at the price it was last traded at. ``prices`` are the
    current prices used for the last point; without them the line stops at the
    newest candle.
    """
    trades = in_order(trades)
    if not trades:
        return []

    times = {coin: [time for time, _ in series] for coin, series in candles.items() if series}
    start = trades[0].time
    moments = sorted({time for series in times.values() for time in series if time > start})
    if now is not None:
        moments = [time for time in moments if time < now]

    held = {}
    last_traded = {}
    upcoming = 0

    def advance(moment):
        nonlocal upcoming
        while upcoming < len(trades) and trades[upcoming].time <= moment:
            trade = trades[upcoming]
            held.setdefault(trade.coin_id, Position()).apply(trade)
            last_traded[trade.coin_id] = trade.price
            upcoming += 1

    def price_at(coin, moment):
        if coin not in times:
            return last_traded[coin]
        # The candle the moment falls in; before the first one, the first price known
        index = max(bisect_right(times[coin], moment) - 1, 0)
        return candles[coin][index][1]

    def point(moment, price_of):
        advance(moment)
        return Point(
            moment,
            value=sum((p.quantity * price_of(coin) for coin, p in held.items() if p.quantity), ZERO),
            cost=sum((p.cost for p in held.values()), ZERO),
        )

    points = [
        point(moment, lambda coin, moment=moment: price_at(coin, moment)) for moment in [start, *moments]
    ]
    if now is not None and prices is not None and now > start:
        points.append(point(now, lambda coin: prices.get(coin) or price_at(coin, now)))
    return points
