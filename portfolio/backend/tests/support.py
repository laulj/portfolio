"""Shared fixtures and helpers for the backend test-suite."""

import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from backend.models import Portfolio, Transaction

User = get_user_model()


class BackendTestCase(TestCase):
    """Base class providing a user, a portfolio and factory helpers."""

    password = "Str0ngPass!23"

    def setUp(self):
        self.user = self.make_user("alice")
        self.portfolio = self.make_portfolio(self.user, "Default")

    # -- factories ---------------------------------------------------------
    def make_user(self, username, password=None, email=None):
        return User.objects.create_user(
            username=username,
            email=email or f"{username}@example.com",
            password=password or self.password,
        )

    def make_portfolio(self, user=None, name="Default"):
        return Portfolio.objects.create(user=user or self.user, name=name)

    def make_tx(
        self,
        portfolio=None,
        user=None,
        type=Transaction.BUY,
        symbol_id="bitcoin",
        symbol="btc",
        price=100.0,
        quantity=1.0,
        days_ago=1,
        **extra,
    ):
        tx = Transaction.objects.create(
            user=user or self.user,
            type=type,
            symbol_id=symbol_id,
            symbol=symbol,
            bought_at=price,
            quantity=quantity,
            created_on=timezone.now() - timedelta(days=days_ago),
            **extra,
        )
        tx.portfolio.add(portfolio or self.portfolio)
        return tx


class TempMediaMixin:
    """Point MEDIA_ROOT at a scratch directory so uploads never touch the repo."""

    @classmethod
    def setUpClass(cls):
        cls._media_root = tempfile.mkdtemp(prefix="portfolio-test-media-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_root)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        shutil.rmtree(cls._media_root, ignore_errors=True)


def png_bytes(size=(2, 2), color="red"):
    """A small, valid PNG for ImageField uploads."""
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()
