"""Sharing, reusing and surviving the price services."""
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest import mock

import requests
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.utils import timezone

from backend import market

FAKE = "backend.tests.fake_market.FakeProvider"
BROKEN = "backend.tests.fake_market.BrokenProvider"


@override_settings(MARKET_PROVIDER=FAKE)
class MarketTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_prices_are_shared_for_a_minute(self):
        with mock.patch(f"{FAKE}.coins", autospec=True, side_effect=market.import_string(FAKE).coins) as coins:
            market.coins_by_id(["bitcoin"])
            market.coins_by_id(["bitcoin"])
            self.assertEqual(coins.call_count, 1)
            # Only the coin that is not known yet is asked for
            market.coins_by_id(["bitcoin", "ethereum"])
            self.assertEqual(coins.call_args.args[1], ["ethereum"])

    def test_the_last_known_price_is_used_when_the_service_is_down(self):
        market.coins_by_id(["bitcoin"])
        later = market.time.time() + 3600
        with override_settings(MARKET_PROVIDER=BROKEN), mock.patch.object(market.time, "time", return_value=later):
            coin = market.coins_by_id(["bitcoin"])["bitcoin"]
            self.assertEqual(coin.price, Decimal(200))
            self.assertTrue(coin.is_old)

    @override_settings(MARKET_PROVIDER=BROKEN)
    def test_a_service_that_failed_is_left_alone_for_a_moment(self):
        with mock.patch(f"{BROKEN}.coins", side_effect=market.MarketUnavailable) as coins:
            self.assertEqual(market.coins_by_id(["bitcoin"]), {})
            self.assertEqual(market.coins_by_id(["bitcoin"]), {})
            self.assertEqual(coins.call_count, 1)

    @override_settings(MARKET_PROVIDER=BROKEN)
    def test_the_front_page_list_fails_clearly_when_nothing_is_known(self):
        with self.assertRaises(market.MarketUnavailable):
            market.top_coins()

    def test_a_coin_without_candles_does_not_raise(self):
        now = timezone.now()
        self.assertEqual(market.candles("tether", "usdt", now - timedelta(days=1), now), [])

    def test_candles_cover_the_whole_period(self):
        for days in (0, 1, 41, 42, 166, 167, 998, 999, 2996, 5000):
            with self.subTest(days=days):
                _, length = market.interval_for(timedelta(days=days))
                self.assertLess(timedelta(days=days) / length, market.MAX_CANDLES)


class LiveProviderTests(SimpleTestCase):
    def answer(self, payload, status=200):
        response = requests.Response()
        response.status_code = status
        response._content = json.dumps(payload).encode()
        return mock.patch("backend.market.requests.get", return_value=response)

    def test_reads_a_coingecko_row(self):
        row = {
            "id": "bitcoin", "symbol": "btc", "name": "Bitcoin", "image": "https://img", "current_price": 0.1,
            "market_cap_rank": 1, "market_cap": 5, "total_volume": None, "price_change_percentage_24h": -1.5,
        }
        with self.answer([row]) as get:
            coin = market.LiveProvider().coins(["bitcoin"])[0]
        self.assertEqual((coin.symbol, coin.price, coin.volume_24h), ("BTC", Decimal("0.1"), None))
        self.assertEqual(get.call_args.kwargs["params"]["ids"], "bitcoin")
        self.assertEqual(get.call_args.kwargs["timeout"], market.TIMEOUT)

    def test_reads_binance_candles(self):
        start = datetime(2026, 1, 1, tzinfo=UTC)
        with self.answer([[int(start.timestamp() * 1000), "87.5", "0", "0", "0"]]):
            candles = market.LiveProvider().candles("bitcoin", "btc", "1d", start)
        self.assertEqual(candles, [(start, Decimal("87.5"))])

    def test_a_refusal_is_one_kind_of_error(self):
        with self.answer({"error": "too many requests"}, status=429):
            with self.assertRaises(market.MarketUnavailable):
                market.LiveProvider().coins()

    def test_a_timeout_is_the_same_kind_of_error(self):
        with mock.patch("backend.market.requests.get", side_effect=requests.Timeout):
            with self.assertRaises(market.MarketUnavailable):
                market.LiveProvider().search("btc")
