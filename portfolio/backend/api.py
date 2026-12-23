"""The JSON API under ``/api/``.

Amounts a person typed (quantity, price) are sent as text so that no digit is
lost. Calculated figures (value, profit) are sent as numbers. Every time carries
its time zone.
"""
import json
from datetime import datetime, timezone as utc_zone
from decimal import ROUND_HALF_UP, Decimal
from functools import wraps

from django.http import HttpResponse, JsonResponse
from django.utils import timezone

from . import ledger, market
from .api_forms import PortfolioForm, TransactionForm, would_oversell
from .models import Portfolio


class NotFound(Exception):
    """It does not exist, or it belongs to someone else."""


def own_or_404(owned, pk):
    found = owned.filter(pk=pk).first()
    if found is None:
        raise NotFound
    return found


class BadJson(Exception):
    """The body is not a JSON object."""


def read_json(request):
    try:
        data = json.loads(request.body)
    except ValueError:
        raise BadJson
    if not isinstance(data, dict):
        raise BadJson
    return data


def api(*methods, reads_json=True):
    """Signed in users only, listed methods only, and JSON in and out."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return problem("Please sign in.", 401)
            if request.method not in methods:
                response = problem("This method is not allowed here.", 405)
                response["Allow"] = ", ".join(methods)
                return response
            try:
                if reads_json and request.method in ("POST", "PUT"):
                    request.json = read_json(request)
                return view(request, *args, **kwargs)
            except BadJson:
                return problem("The request must be a JSON object.", 400)
            except NotFound:
                return problem("Not found.", 404)
            except market.MarketUnavailable:
                return problem("Prices are not available right now. Try again in a minute.", 503)

        return wrapper

    return decorator


def unknown(request):
    return problem("Not found.", 404)


def cents(amount):
    """Rounded the way the page rounds, so the chart and the total agree."""
    return float(amount.quantize(Decimal("0.01"), ROUND_HALF_UP))


def problem(message, status, fields=None):
    return JsonResponse({"error": message, "fields": fields or {}}, status=status)


def invalid(form):
    fields = {name: [str(error) for error in errors] for name, errors in form.errors.items()}
    return problem("Please check the highlighted fields.", 400, fields)


def number(value):
    return None if value is None else float(value)


def text(value):
    """A decimal without trailing zeros or an exponent: 0.5, not 5E-1."""
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def moment(value):
    return value.astimezone(utc_zone.utc).isoformat().replace("+00:00", "Z")


def portfolio_json(portfolio):
    return {"id": portfolio.id, "name": portfolio.name}


def transaction_json(tx):
    return {
        "id": tx.id,
        "type": tx.type,
        "coin_id": tx.symbol_id,
        "symbol": tx.symbol.upper(),
        "price": text(tx.bought_at),
        "quantity": text(tx.quantity),
        "tx_id": tx.tx_id,
        "comment": tx.comment,
        "created_on": moment(tx.created_on),
        "portfolios": [portfolio.id for portfolio in tx.portfolio.all()],
    }


def coin_json(coin):
    return {
        "id": coin.id,
        "symbol": coin.symbol,
        "name": coin.name,
        "image": coin.image,
        "rank": coin.rank,
        "price": number(coin.price),
        "market_cap": number(coin.market_cap),
        "volume_24h": number(coin.volume_24h),
        "change_24h": number(coin.change_24h),
        "change_7d": number(coin.change_7d),
    }


# -- portfolios --------------------------------------------------------------
@api("GET", "POST")
def portfolios(request):
    if request.method == "GET":
        return JsonResponse(
            {"portfolios": [portfolio_json(p) for p in request.user.whose_portfolio.order_by("id")]}
        )
    form = PortfolioForm(request.json, instance=Portfolio(user=request.user))
    if not form.is_valid():
        return invalid(form)
    return JsonResponse(portfolio_json(form.save()), status=201)


@api("PUT", "DELETE")
def portfolio(request, portfolio_id):
    owned = own_or_404(request.user.whose_portfolio, portfolio_id)
    if request.method == "PUT":
        form = PortfolioForm(request.json, instance=owned)
        if not form.is_valid():
            return invalid(form)
        return JsonResponse(portfolio_json(form.save()))

    if request.user.whose_portfolio.count() == 1:
        return problem("You can't delete your only portfolio.", 409)
    owned.delete_with_transactions()
    return HttpResponse(status=204)


@api("GET")
def summary(request, portfolio_id):
    """Everything the dashboard shows except the chart."""
    owned = own_or_404(request.user.whose_portfolio, portfolio_id)
    transactions = list(owned.transaction_set.all())
    symbols = {tx.symbol_id: tx.symbol.upper() for tx in transactions}
    positions = ledger.positions(tx.as_trade() for tx in transactions)
    held = {coin: position for coin, position in positions.items() if position.quantity}
    coins = market.coins_by_id(held)

    rows = []
    unpriced = []
    net_worth = cost = profit = ledger.ZERO
    for coin_id, position in held.items():
        coin = coins.get(coin_id) or market.Coin(id=coin_id, symbol=symbols[coin_id], name=symbols[coin_id])
        value = unrealized = None
        if coin.price is None:
            unpriced.append(coin.symbol)
        else:
            value = position.quantity * coin.price
            unrealized = position.unrealized(coin.price)
            net_worth += value
            cost += position.cost
            profit += unrealized
        rows.append({
            "coin": coin_json(coin),
            "quantity": text(position.quantity),
            "average_cost": number(position.average_cost),
            "cost": number(position.cost),
            "value": number(value),
            "unrealized": number(unrealized),
            "unrealized_percent": (
                None if unrealized is None else number(ledger.percent(unrealized, position.cost))
            ),
        })
    rows.sort(key=lambda row: row["value"] or 0, reverse=True)

    fetched = [coin.fetched_at for coin in coins.values()]
    return JsonResponse({
        "portfolio": portfolio_json(owned),
        "has_transactions": bool(transactions),
        "net_worth": number(net_worth),
        "cost": number(cost),
        "unrealized": number(profit),
        "unrealized_percent": number(ledger.percent(profit, cost)),
        "realized": number(sum((p.realized for p in positions.values()), ledger.ZERO)),
        "positions": rows,
        # Coins left out of the totals because nobody could price them
        "unpriced": unpriced,
        "prices_from": (
            moment(datetime.fromtimestamp(min(fetched), utc_zone.utc)) if fetched else None
        ),
        "prices_are_old": any(coin.is_old for coin in coins.values()),
    })


@api("GET")
def history(request, portfolio_id):
    """Net worth over time, for the chart."""
    owned = own_or_404(request.user.whose_portfolio, portfolio_id)
    transactions = list(owned.transaction_set.all())
    if not transactions:
        return JsonResponse({"points": []})
    now = timezone.now()
    symbols = {tx.symbol_id: tx.symbol for tx in transactions}
    start = min(tx.created_on for tx in transactions)
    candles = {coin: market.candles(coin, symbol, start, now) for coin, symbol in symbols.items()}
    prices = {coin.id: coin.price for coin in market.coins_by_id(symbols).values()}
    points = ledger.net_worth_history([tx.as_trade() for tx in transactions], candles, now, prices)
    # The chart works in whole seconds and accepts each one only once
    by_second = {int(point.time.timestamp()): point for point in points}
    return JsonResponse({
        "points": [
            {"time": second, "value": cents(point.value), "cost": cents(point.cost)}
            for second, point in by_second.items()
        ]
    })


# -- transactions ------------------------------------------------------------
@api("GET", "POST")
def transactions(request):
    owned = request.user.whose_transaction.prefetch_related("portfolio")
    if request.method == "GET":
        return JsonResponse(
            {"transactions": [transaction_json(tx) for tx in owned.order_by("-created_on", "-id")]}
        )
    form = TransactionForm(request.json, user=request.user)
    if not form.is_valid():
        return invalid(form)
    return JsonResponse(transaction_json(form.save()), status=201)


@api("GET", "PUT", "DELETE")
def transaction(request, tx_id):
    tx = own_or_404(request.user.whose_transaction, tx_id)
    if request.method == "GET":
        return JsonResponse(transaction_json(tx))
    if request.method == "PUT":
        form = TransactionForm(request.json, user=request.user, instance=tx)
        if not form.is_valid():
            return invalid(form)
        return JsonResponse(transaction_json(form.save()))

    if any(would_oversell(portfolio, replaced=tx) for portfolio in tx.portfolio.all()):
        return problem(f"A later {tx.symbol.upper()} sale depends on this purchase. Delete that sale first.", 409)
    tx.delete()
    return HttpResponse(status=204)


# -- market ------------------------------------------------------------------
def coins(request):
    """The largest coins. Open to visitors, because the front page shows them."""
    if request.method != "GET":
        return problem("This method is not allowed here.", 405)
    try:
        found = market.top_coins()
    except market.MarketUnavailable:
        return problem("Prices are not available right now. Try again in a minute.", 503)
    return JsonResponse({"coins": [coin_json(coin) for coin in found]})


@api("GET")
def coin_search(request):
    query = request.GET.get("q", "").strip()
    if len(query) < 2:
        return JsonResponse({"coins": []})
    return JsonResponse({
        "coins": [
            {"id": coin.id, "symbol": coin.symbol, "name": coin.name, "image": coin.image}
            for coin in market.search(query)[:20]
        ]
    })

