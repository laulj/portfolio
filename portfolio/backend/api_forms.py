"""Checks on what the JSON API receives."""
from datetime import datetime
from decimal import Decimal

from django import forms
from django.db import transaction
from django.utils import timezone

from . import ledger, market
from .models import Portfolio, Transaction

SMALLEST = Decimal("1e-18")


def would_oversell(portfolio, replaced=None, trade=None):
    """Whether a change leaves a sale of more coins than were held at that moment.

    ``replaced`` is the transaction being edited or deleted, ``trade`` what takes
    its place. A shortfall that was already there does not block the change, so
    that old data can still be repaired.
    """
    existing = list(portfolio.transaction_set.all())
    before = [tx.as_trade() for tx in existing]
    after = [tx.as_trade() for tx in existing if replaced is None or tx.pk != replaced.pk]
    if trade is not None:
        after.append(trade)
    return ledger.first_shortfall(after) is not None and ledger.first_shortfall(before) is None


class PortfolioForm(forms.ModelForm):
    class Meta:
        model = Portfolio
        fields = ["name"]

    def clean_name(self):
        name = self.cleaned_data["name"]
        others = Portfolio.objects.filter(user=self.instance.user, name__iexact=name)
        if others.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("You already have a portfolio with that name.")
        return name


class MomentField(forms.Field):
    """An ISO 8601 time that says which time zone it is in."""

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            moment = datetime.fromisoformat(str(value))
        except ValueError:
            raise forms.ValidationError("Enter a valid date and time.")
        if moment.tzinfo is None:
            raise forms.ValidationError("The time must include its time zone.")
        return moment


class TransactionForm(forms.Form):
    type = forms.ChoiceField(choices=Transaction.ACTION)
    coin_id = forms.CharField(max_length=150)
    price = forms.DecimalField(min_value=0, max_digits=38, decimal_places=18)
    quantity = forms.DecimalField(min_value=SMALLEST, max_digits=38, decimal_places=18)
    portfolios = forms.ModelMultipleChoiceField(
        queryset=Portfolio.objects.none(),
        error_messages={"invalid_choice": "That portfolio does not exist."},
    )
    tx_id = forms.RegexField(
        r"^[a-zA-Z0-9]*$",
        max_length=150,
        required=False,
        error_messages={"invalid": "Use letters and digits only."},
    )
    comment = forms.CharField(required=False)
    created_on = MomentField()

    def __init__(self, data, *, user, instance=None):
        super().__init__(data)
        self.user = user
        self.instance = instance
        self.fields["portfolios"].queryset = Portfolio.objects.filter(user=user)

    def clean_coin_id(self):
        coin_id = self.cleaned_data["coin_id"]
        if self.instance is not None and self.instance.symbol_id == coin_id:
            self.symbol = self.instance.symbol
            return coin_id
        coin = market.coins_by_id([coin_id]).get(coin_id)
        if coin is None:
            raise forms.ValidationError("That coin could not be found. Pick one from the list.")
        self.symbol = coin.symbol
        return coin_id

    def clean_created_on(self):
        moment = self.cleaned_data["created_on"]
        if moment > timezone.now():
            raise forms.ValidationError("The date is in the future.")
        return moment

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        trade = ledger.Trade(
            coin_id=data["coin_id"],
            type=data["type"],
            quantity=data["quantity"],
            price=data["price"],
            time=data["created_on"],
            # A new transaction comes after the ones already at the same moment
            id=self.instance.pk if self.instance else float("inf"),
        )
        chosen = set(data["portfolios"])
        left = set(self.instance.portfolio.all()) - chosen if self.instance else set()
        short = [p.name for p in chosen if would_oversell(p, self.instance, trade)]
        short += [p.name for p in left if would_oversell(p, self.instance)]
        if short:
            names = ", ".join(sorted(short))
            self.add_error("quantity", f"{names} would not hold enough {self.symbol.upper()} for every sale.")
        return data

    @transaction.atomic
    def save(self):
        data = self.cleaned_data
        tx = self.instance or Transaction(user=self.user)
        tx.type = data["type"]
        tx.symbol_id = data["coin_id"]
        tx.symbol = self.symbol
        tx.bought_at = data["price"]
        tx.quantity = data["quantity"]
        tx.tx_id = data["tx_id"]
        tx.comment = data["comment"]
        tx.created_on = data["created_on"]
        tx.save()
        tx.portfolio.set(data["portfolios"])
        return tx
