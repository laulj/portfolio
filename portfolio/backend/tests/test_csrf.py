"""Requests that change data must carry Django's cross-site request token."""

from django.test import Client
from django.urls import reverse

from backend.models import Portfolio, Transaction

from .support import BackendTestCase


class CsrfTests(BackendTestCase):
    def setUp(self):
        super().setUp()
        self.strict = Client(enforce_csrf_checks=True)
        self.strict.force_login(self.user)
        self.tx = self.make_tx()

    def test_deleting_a_transaction_without_a_token_is_refused(self):
        response = self.strict.post(reverse("backend:tx", args=[self.tx.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Transaction.objects.filter(pk=self.tx.pk).exists())

    def test_editing_a_transaction_without_a_token_is_refused(self):
        response = self.strict.put(
            reverse("backend:tx", args=[self.tx.id]), data="{}", content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_deleting_a_portfolio_without_a_token_is_refused(self):
        spare = self.make_portfolio(name="Spare")
        response = self.strict.post(reverse("backend:portfolio_id", args=[spare.id]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Portfolio.objects.filter(pk=spare.pk).exists())

    def test_the_token_on_the_page_is_accepted(self):
        """The bundles read the token from the logout form in the layout."""
        page = self.strict.get(reverse("backend:transactionHistory"))
        self.assertContains(page, "csrfmiddlewaretoken")
        response = self.strict.post(
            reverse("backend:tx", args=[self.tx.id]),
            headers={"X-CSRFToken": self.strict.cookies["csrftoken"].value},
        )
        self.assertEqual(response.status_code, 204)
