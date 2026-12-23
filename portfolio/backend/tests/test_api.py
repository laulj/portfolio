"""The JSON API of the new frontend."""
import json
from datetime import UTC, datetime, timedelta, timezone

from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse
from django.utils import timezone as clock

from backend.models import Portfolio, Transaction

from .support import BackendTestCase


@override_settings(MARKET_PROVIDER="backend.tests.fake_market.FakeProvider")
class ApiTestCase(BackendTestCase):
    def setUp(self):
        super().setUp()
        cache.clear()
        self.addCleanup(cache.clear)
        self.client.force_login(self.user)

    def url(self, name, *args):
        return reverse(f"backend:api_{name}", args=args)

    def send(self, method, name, /, *args, **data):
        return getattr(self.client, method)(
            self.url(name, *args), data=json.dumps(data), content_type="application/json"
        )

    def body(self, **overrides):
        return {
            "type": "B",
            "coin_id": "bitcoin",
            "price": "100",
            "quantity": "2",
            "portfolios": [self.portfolio.id],
            "tx_id": "",
            "comment": "",
            "created_on": (clock.now() - timedelta(days=1)).isoformat(),
            **overrides,
        }

    def add(self, **overrides):
        response = self.send("post", "transactions", **self.body(**overrides))
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def refused(self, field, **overrides):
        response = self.send("post", "transactions", **self.body(**overrides))
        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn(field, response.json()["fields"])
        return response.json()["fields"][field]


class AccessTests(ApiTestCase):
    def test_visitors_are_asked_to_sign_in(self):
        self.client.logout()
        for name, args in (
            ("portfolios", []), ("portfolio", [1]), ("summary", [1]), ("history", [1]),
            ("transactions", []), ("transaction", [1]), ("coin_search", []),
        ):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(self.url(name, *args)).status_code, 401)

    def test_other_peoples_data_does_not_exist(self):
        bob = self.make_user("bob")
        theirs = self.make_portfolio(bob, "Bobs")
        tx = self.make_tx(user=bob, portfolio=theirs)
        for name, pk in (("summary", theirs.id), ("history", theirs.id), ("transaction", tx.id)):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(self.url(name, pk)).status_code, 404)
        self.assertEqual(self.send("delete", "portfolio", theirs.id).status_code, 404)
        self.assertEqual(self.send("delete", "transaction", tx.id).status_code, 404)
        self.assertEqual(self.send("put", "transaction", tx.id, **self.body()).status_code, 404)
        self.refused("portfolios", portfolios=[theirs.id])
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

    def test_changes_need_the_cross_site_token(self):
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.user)
        response = strict.post(self.url("portfolios"), data="{}", content_type="application/json")
        self.assertEqual(response.status_code, 403)

    def test_bad_requests_are_answered_with_json(self):
        for data in ("not json", "[]"):
            response = self.client.post(self.url("transactions"), data=data, content_type="application/json")
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.json())
        self.assertEqual(self.client.patch(self.url("transactions")).status_code, 405)


class SummaryTests(ApiTestCase):
    """The stand-in prices are $200 for BTC, $20 for ETH and $1 for USDT."""

    def summary(self):
        return self.client.get(self.url("summary", self.portfolio.id)).json()

    def test_profit_after_a_partial_sale(self):
        self.make_tx(price=100, quantity=10, days_ago=5)
        self.make_tx(type="S", price=200, quantity=5, days_ago=1)
        result = self.summary()
        self.assertEqual(result["positions"][0]["average_cost"], 100)
        self.assertEqual(result["positions"][0]["unrealized_percent"], 100)
        self.assertEqual((result["net_worth"], result["cost"]), (1000, 500))
        self.assertEqual((result["unrealized"], result["realized"]), (500, 500))

    def test_total_profit_is_weighted_by_the_money_invested(self):
        """BTC doubled and ETH halved on twice the money: together that is zero."""
        self.make_tx(price=100, quantity=1)
        self.make_tx(symbol_id="ethereum", symbol="eth", price=40, quantity=5)
        result = self.summary()
        self.assertEqual((result["net_worth"], result["cost"]), (300, 300))
        self.assertEqual(result["unrealized_percent"], 0)

    def test_a_fully_sold_coin_is_not_listed_but_its_profit_counts(self):
        self.make_tx(price=100, quantity=2, days_ago=5)
        self.make_tx(type="S", price=120, quantity=2, days_ago=1)
        result = self.summary()
        self.assertEqual(result["positions"], [])
        self.assertEqual(result["realized"], 40)
        self.assertTrue(result["has_transactions"])
        self.assertIsNone(result["unrealized_percent"])

    def test_one_coin_without_a_price_does_not_affect_the_others(self):
        self.make_tx(price=100, quantity=1)
        self.make_tx(symbol_id="obscure", symbol="obs", price=5, quantity=10)
        result = self.summary()
        self.assertEqual((result["net_worth"], result["cost"]), (200, 100))
        self.assertEqual(result["unpriced"], ["OBS"])

    @override_settings(MARKET_PROVIDER="backend.tests.fake_market.BrokenProvider")
    def test_holdings_still_show_when_the_price_service_is_down(self):
        self.make_tx(quantity=3)
        result = self.summary()
        self.assertEqual(result["positions"][0]["quantity"], "3")
        self.assertIsNone(result["positions"][0]["value"])
        self.assertEqual(result["unpriced"], ["BTC"])

    def test_an_empty_portfolio(self):
        result = self.summary()
        self.assertFalse(result["has_transactions"])
        self.assertEqual((result["positions"], result["net_worth"]), ([], 0))
        self.assertEqual(self.client.get(self.url("history", self.portfolio.id)).json(), {"points": []})

    def test_history_ends_at_the_current_value_and_moves_forward(self):
        self.make_tx(price=100, quantity=1, days_ago=1)
        self.make_tx(price=100, quantity=1, days_ago=3)  # entered later, dated earlier
        points = self.client.get(self.url("history", self.portfolio.id)).json()["points"]
        self.assertEqual(points[0]["value"], 100)  # one coin at the $100 candle
        self.assertEqual(points[-1]["value"], 400)  # two coins at $200 now
        times = [point["time"] for point in points]
        self.assertEqual(times, sorted(set(times)))

    def test_the_chart_rounds_half_a_cent_up_like_the_page(self):
        self.make_tx(price=100, quantity="0.100025", days_ago=1)  # worth $20.005 now
        points = self.client.get(self.url("history", self.portfolio.id)).json()["points"]
        self.assertEqual(points[-1]["value"], 20.01)


class TransactionTests(ApiTestCase):
    def test_add_and_list(self):
        self.add(quantity="0.123456789", comment="first")
        listed = self.client.get(self.url("transactions")).json()["transactions"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["symbol"], "BTC")
        self.assertEqual(listed[0]["quantity"], "0.123456789")
        self.assertEqual(listed[0]["portfolios"], [self.portfolio.id])

    def test_newest_first(self):
        old = self.add(created_on="2025-01-01T00:00:00Z")
        new = self.add(created_on="2025-06-01T00:00:00Z")
        older = self.add(created_on="2024-01-01T00:00:00Z")
        listed = self.client.get(self.url("transactions")).json()["transactions"]
        self.assertEqual([tx["id"] for tx in listed], [new["id"], old["id"], older["id"]])

    def test_the_current_time_in_malaysia_is_accepted(self):
        """It used to be read as UTC, which is 8 hours in the future."""
        malaysia = timezone(timedelta(hours=8))
        local = datetime.now(malaysia).replace(microsecond=0)
        added = self.add(created_on=local.isoformat())
        self.assertEqual(datetime.fromisoformat(added["created_on"]), local)
        self.assertTrue(added["created_on"].endswith("Z"))
        self.assertEqual(Transaction.objects.get().created_on, local.astimezone(UTC))

    def test_times_that_are_refused(self):
        self.assertEqual(self.refused("created_on", created_on="2026-01-01T10:00:00"),
                         ["The time must include its time zone."])
        future = (clock.now() + timedelta(hours=1)).isoformat()
        self.assertEqual(self.refused("created_on", created_on=future), ["The date is in the future."])
        self.refused("created_on", created_on="yesterday")

    def test_values_that_are_refused(self):
        self.refused("quantity", quantity="0")
        self.refused("quantity", quantity="-1")
        self.refused("quantity", quantity="NaN")
        self.refused("price", price="-1")
        self.refused("coin_id", coin_id="no-such-coin")
        self.refused("portfolios", portfolios=[])
        self.refused("tx_id", tx_id="<script>")

    def test_a_sale_needs_enough_coins_at_that_moment(self):
        self.add(quantity="2", created_on="2025-06-01T00:00:00Z")
        self.refused("quantity", type="S", quantity="3")
        self.refused("quantity", type="S", quantity="1", created_on="2025-05-01T00:00:00Z")
        self.add(type="S", quantity="2")

    def test_a_sale_is_checked_in_every_chosen_portfolio(self):
        second = self.make_portfolio(name="Second")
        self.add(quantity="2")
        self.refused("quantity", type="S", quantity="1", portfolios=[self.portfolio.id, second.id],
                     created_on=clock.now().isoformat())

    def test_edit(self):
        added = self.add()
        response = self.send("put", "transaction", added["id"], **self.body(quantity="7", comment="fixed"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()["quantity"], response.json()["comment"]), ("7", "fixed"))

    def test_a_purchase_that_a_sale_depends_on_is_protected(self):
        second = self.make_portfolio(name="Second")
        bought = self.add(quantity="5", created_on="2025-01-01T00:00:00Z")
        self.add(type="S", quantity="4", created_on="2025-02-01T00:00:00Z")
        same_day = {"created_on": "2025-01-01T00:00:00Z"}
        for change in ({"quantity": "3"}, {"type": "S", "quantity": "1"}, {"quantity": "5", "portfolios": [second.id]}):
            with self.subTest(change=change):
                response = self.send("put", "transaction", bought["id"], **self.body(**{**same_day, **change}))
                self.assertEqual(response.status_code, 400)
                self.assertIn("quantity", response.json()["fields"])
        self.assertEqual(self.send("delete", "transaction", bought["id"]).status_code, 409)
        self.assertEqual(
            self.send("put", "transaction", bought["id"], **self.body(**same_day, quantity="4")).status_code, 200
        )

    def test_delete(self):
        added = self.add()
        self.assertEqual(self.send("delete", "transaction", added["id"]).status_code, 204)
        self.assertFalse(Transaction.objects.exists())

    def test_old_data_with_a_shortfall_can_still_be_repaired(self):
        sale = self.make_tx(type="S", quantity=1)
        response = self.send("put", "transaction", sale.id, **self.body(type="B", quantity="1"))
        self.assertEqual(response.status_code, 200)


class PortfolioTests(ApiTestCase):
    def test_add_rename_and_list(self):
        added = self.send("post", "portfolios", name="LongTerm").json()
        self.assertEqual(self.send("put", "portfolio", added["id"], name="Hold").json()["name"], "Hold")
        names = [p["name"] for p in self.client.get(self.url("portfolios")).json()["portfolios"]]
        self.assertEqual(names, ["Default", "Hold"])

    def test_names_are_unique_per_person(self):
        response = self.send("post", "portfolios", name="default")
        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.json()["fields"])
        self.make_portfolio(self.make_user("bob"), "Shared")
        self.assertEqual(self.send("post", "portfolios", name="Shared").status_code, 201)

    def test_deleting_keeps_transactions_that_are_in_another_portfolio(self):
        second = self.make_portfolio(name="Second")
        only_here = self.make_tx(portfolio=second)
        shared = self.make_tx(portfolio=second)
        shared.portfolio.add(self.portfolio)
        self.assertEqual(self.send("delete", "portfolio", second.id).status_code, 204)
        self.assertFalse(Portfolio.objects.filter(pk=second.pk).exists())
        self.assertFalse(Transaction.objects.filter(pk=only_here.pk).exists())
        self.assertTrue(Transaction.objects.filter(pk=shared.pk).exists())

    def test_the_only_portfolio_stays(self):
        self.assertEqual(self.send("delete", "portfolio", self.portfolio.id).status_code, 409)


class CoinTests(ApiTestCase):
    def test_visitors_can_see_the_market(self):
        self.client.logout()
        coins = self.client.get(self.url("coins")).json()["coins"]
        self.assertEqual((coins[0]["symbol"], coins[0]["price"]), ("BTC", 200))

    def test_search(self):
        found = self.client.get(self.url("coin_search"), {"q": "eth"}).json()["coins"]
        self.assertEqual([coin["id"] for coin in found], ["ethereum"])
        self.assertEqual(self.client.get(self.url("coin_search"), {"q": "e"}).json(), {"coins": []})

    @override_settings(MARKET_PROVIDER="backend.tests.fake_market.BrokenProvider")
    def test_no_prices_is_said_plainly(self):
        response = self.client.get(self.url("coins"))
        self.assertEqual(response.status_code, 503)
        self.assertIn("Try again", response.json()["error"])
