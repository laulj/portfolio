from django.urls import path, re_path

from . import accounts, api, pages

app_name = "backend"

urlpatterns = [
    path("api/session", accounts.session, name="api_session"),
    path("api/login", accounts.sign_in, name="api_login"),
    path("api/logout", accounts.sign_out, name="api_logout"),
    path("api/register", accounts.register, name="api_register"),
    path("api/profile", accounts.profile, name="api_profile"),
    path("api/password", accounts.password, name="api_password"),
    path("api/portfolios", api.portfolios, name="api_portfolios"),
    path("api/portfolios/<int:portfolio_id>", api.portfolio, name="api_portfolio"),
    path("api/portfolios/<int:portfolio_id>/summary", api.summary, name="api_summary"),
    path("api/portfolios/<int:portfolio_id>/history", api.history, name="api_history"),
    path("api/transactions", api.transactions, name="api_transactions"),
    path("api/transactions/<int:tx_id>", api.transaction, name="api_transaction"),
    path("api/coins", api.coins, name="api_coins"),
    path("api/coins/search", api.coin_search, name="api_coin_search"),
    re_path(r"^api/", api.unknown, name="api_unknown"),
    # The pages of the frontend, see frontend/src/App.tsx
    path("", pages.page, name="index"),
    path("dashboard", pages.page, name="dashboard"),
    path("transactions", pages.page, name="transactions"),
    path("login", pages.page, name="login"),
    path("register", pages.page, name="register"),
    path("profile", pages.page, name="profile"),
    re_path(r"^", pages.unknown_page, name="unknown"),
]
