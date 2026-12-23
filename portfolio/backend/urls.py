from django.urls import path

from . import api, views

app_name = "backend"

urlpatterns = [
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("dashboard", views.dashboard, name="dashboard"),
    path("transaction", views.transaction, name="transaction"),
    path("transactionHistory", views.transactionHistory, name="transactionHistory"),
    path("userProfile", views.userProfile, name="userProfile"),
    # API Routes
    path("portfolio",views.portfolio, name="portfolio"),
    path("portfolio/<int:portf_id>", views.portfolio_id, name="portfolio_id"),
    path("txs", views.txs, name="txs"),
    path("tx/<int:tx_id>", views.tx, name="tx"),
    path("txs_data/<int:portfolio_id>", views.txs_data, name="txs_data"),
    # The JSON API of the new frontend
    path("api/portfolios", api.portfolios, name="api_portfolios"),
    path("api/portfolios/<int:portfolio_id>", api.portfolio, name="api_portfolio"),
    path("api/portfolios/<int:portfolio_id>/summary", api.summary, name="api_summary"),
    path("api/portfolios/<int:portfolio_id>/history", api.history, name="api_history"),
    path("api/transactions", api.transactions, name="api_transactions"),
    path("api/transactions/<int:tx_id>", api.transaction, name="api_transaction"),
    path("api/coins", api.coins, name="api_coins"),
    path("api/coins/search", api.coin_search, name="api_coin_search"),
]
