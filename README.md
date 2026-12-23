# Portfolio Tracker

Record what you paid for each coin and see what it is worth now. Prices come from
[CoinGecko](https://www.coingecko.com) and price history from [Binance](https://www.binance.com).

- **Market:** coins by market value, with a search. No account needed.
- **Dashboard:** net worth, profit, a chart over time and every holding, for each of your portfolios.
- **Transactions:** what you bought and sold, to filter, edit and delete.

It started as the final project for CS50's Web Programming with Python and JavaScript.

## How it is built

| Part | What it is |
| --- | --- |
| `portfolio/backend/` | Django 5.2 app on SQLite. It answers under `/api/` in JSON. |
| `portfolio/backend/ledger.py` | The maths: holdings, average cost, profit and the chart, worked out from the transactions alone. |
| `portfolio/backend/market.py` | Prices and history, cached. When a service is down, the last known prices are used and the page says so. |
| `frontend/` | The pages: React, TypeScript and plain CSS, built with Vite. Django serves the result. |

Profit is measured against the average cost. Buying two coins at $100 and $200 makes the average $150, and
selling one leaves that average as it is.

## Work on it

You need Python 3.14 and Node 24.

```bash
cp .env.example .env    # then fill in SECRET_KEY, the file says how

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd portfolio
../.venv/bin/python manage.py migrate
../.venv/bin/python manage.py runserver
```

In a second terminal, start the pages, which reload as you edit them:

```bash
cd frontend
npm ci
npm run dev             # http://localhost:5173
```

`npm run build` puts the pages where Django serves them itself, at http://localhost:8000.

## Tests

```bash
cd portfolio && ../.venv/bin/python manage.py test backend    # the API and the maths

cd frontend
npm test                # number and date formats
npm run build           # checks the types too
E2E_PYTHON=../.venv/bin/python npm run e2e    # the whole app in Chrome, desktop and phone
```

The browser tests need a build first. They use their own database and made-up prices, so they never call
CoinGecko or Binance. GitHub runs all of this on every pull request.

## Settings

All of them are environment variables, listed in [`.env.example`](.env.example). With `DEBUG=False`, set
`ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS` when the app is behind HTTPS.
`python manage.py createsuperuser` makes an account for `/admin/`.

## Container image

Every push to `main` publishes `ghcr.io/laulj/portfolio:latest`.

## License

See [LICENSE](LICENSE).
