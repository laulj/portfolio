"""The money maths, on examples small enough to check by hand."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D

from django.test import SimpleTestCase

from backend.ledger import Trade, first_shortfall, net_worth_history, percent, positions

START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def day(number):
    return START + timedelta(days=number)


def buy(quantity, price, on, coin="bitcoin", id=0):
    return Trade(coin, "B", D(str(quantity)), D(str(price)), day(on), id)


def sell(quantity, price, on, coin="bitcoin", id=0):
    return Trade(coin, "S", D(str(quantity)), D(str(price)), day(on), id)


class PositionTests(SimpleTestCase):
    def test_partial_sale_keeps_the_average_cost(self):
        """Buy 10 at $100, sell 5 at $200: the rest still cost $100 each."""
        held = positions([buy(10, 100, 0), sell(5, 200, 4)])["bitcoin"]
        self.assertEqual(held.quantity, 5)
        self.assertEqual(held.average_cost, 100)
        self.assertEqual(held.realized, 500)
        self.assertEqual(held.unrealized(D(200)), 500)
        self.assertEqual(percent(held.unrealized(D(200)), held.cost), 100)

    def test_purchases_at_different_prices_are_averaged(self):
        held = positions([buy(1, 100, 0), buy(3, 200, 1)])["bitcoin"]
        self.assertEqual(held.average_cost, 175)

    def test_full_sale_leaves_only_realized_profit(self):
        held = positions([buy(2, 100, 0), sell(2, 120, 1)])["bitcoin"]
        self.assertEqual((held.quantity, held.cost, held.average_cost), (0, 0, 0))
        self.assertEqual(held.realized, 40)

    def test_buying_again_after_a_full_sale_starts_a_new_average(self):
        held = positions([buy(2, 100, 0), sell(2, 120, 1), buy(1, 300, 2)])["bitcoin"]
        self.assertEqual(held.average_cost, 300)
        self.assertEqual(held.realized, 40)

    def test_entry_order_does_not_matter(self):
        trades = [buy(10, 100, 0), sell(5, 200, 4), buy(5, 300, 5)]
        self.assertEqual(positions(trades), positions(trades[::-1]))

    def test_coins_are_kept_apart(self):
        held = positions([buy(1, 100, 0), buy(5, 10, 0, coin="ethereum")])
        self.assertEqual(held["bitcoin"].cost, 100)
        self.assertEqual(held["ethereum"].cost, 50)

    def test_small_amounts_are_exact(self):
        held = positions([buy("0.1", 3, 0), buy("0.2", 3, 1)])["bitcoin"]
        self.assertEqual(held.quantity, D("0.3"))

    def test_percent_of_a_free_coin_is_unknown(self):
        self.assertIsNone(percent(D(10), D(0)))


class ShortfallTests(SimpleTestCase):
    def test_enough_coins_at_every_moment(self):
        self.assertIsNone(first_shortfall([buy(2, 1, 0), sell(1, 1, 1), sell(1, 1, 2)]))

    def test_a_later_purchase_does_not_cover_an_earlier_sale(self):
        early = sell(1, 1, 0)
        self.assertEqual(first_shortfall([early, buy(1, 1, 1)]), early)

    def test_another_coin_does_not_cover_a_sale(self):
        self.assertIsNotNone(first_shortfall([buy(5, 1, 0, coin="ethereum"), sell(1, 1, 1)]))


class HistoryTests(SimpleTestCase):
    def setUp(self):
        # $100 on the first day, $200 on the second, and so on
        self.candles = {"bitcoin": [(day(n), D(100 * (n + 1))) for n in range(5)]}

    def values(self, trades, candles=None, **kwargs):
        points = net_worth_history(trades, self.candles if candles is None else candles, **kwargs)
        return [point.value for point in points]

    def test_every_point_values_all_coins_at_that_moments_price(self):
        """The old chart dropped at the second purchase."""
        self.assertEqual(self.values([buy(1, 100, 0), buy(1, 350, 2.5)]), [100, 200, 300, 800, 1000])

    def test_entry_order_does_not_matter(self):
        trades = [buy(1, 100, 0, id=2), buy(1, 350, 2.5, id=1)]
        self.assertEqual(self.values(trades), self.values(trades[::-1]))

    def test_the_line_starts_at_the_first_purchase(self):
        points = net_worth_history([buy(1, 250, 1.5)], self.candles)
        self.assertEqual((points[0].time, points[0].value), (day(1.5), 200))
        self.assertEqual([point.time for point in points[1:]], [day(2), day(3), day(4)])

    def test_what_was_paid_follows_purchases_and_sales(self):
        points = net_worth_history([buy(2, 100, 0), buy(2, 300, 1), sell(1, 900, 3)], self.candles)
        self.assertEqual([point.cost for point in points], [200, 800, 800, 600, 600])

    def test_the_last_point_uses_the_current_price(self):
        values = self.values([buy(2, 100, 0)], now=day(4.5), prices={"bitcoin": D(999)})
        self.assertEqual(values[-2:], [1000, 1998])

    def test_a_full_sale_ends_at_zero(self):
        self.assertEqual(self.values([buy(1, 100, 0), sell(1, 300, 2)]), [100, 200, 0, 0, 0])

    def test_a_coin_without_candles_keeps_its_traded_price(self):
        trades = [buy(1, 100, 0), buy(50, 1, 1, coin="tether")]
        self.assertEqual(self.values(trades), [100, 250, 350, 450, 550])

    def test_no_transactions_no_line(self):
        self.assertEqual(self.values([]), [])
