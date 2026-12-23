# Portfolio Tracker

Record what you paid for each coin and see what it is worth now. Prices come from
[CoinGecko](https://www.coingecko.com) and price history from [Binance](https://www.binance.com).

- **Market:** coins by market value, with a search. No account needed.
- **Dashboard:** net worth, profit, a chart over time and every holding, for each of your portfolios.
- **Transactions:** what you bought and sold, to filter, edit and delete.

<p>
  <img src="docs/dashboard.png" alt="The dashboard with net worth, a chart and three holdings" width="68%">
  <img src="docs/dashboard-phone.png" alt="The same dashboard on a phone" width="22%">
</p>

The coins and prices in these pictures are made up.

It started as the final project for CS50's Web Programming with Python and JavaScript.

## Run it

You need [Docker](https://docs.docker.com/get-started/get-docker/).

```bash
git clone https://github.com/laulj/portfolio.git
cd portfolio
docker compose up
```

Then open http://localhost:8000 and create an account.

Accounts, transactions and images are kept in a Docker volume, so they are still there after an update or a
rebuild. `docker compose down` keeps them too, and `docker compose down --volumes` erases them.

| To | Run |
| --- | --- |
| Update | `git pull && docker compose up --build` |
| Back up the data into `./backup` | `docker compose stop && docker compose cp app:/data ./backup && docker compose start` |
| Make an account for `/admin/` | `docker compose exec app python manage.py createsuperuser` |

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

## Put it online

Every push to `main` that passes the tests publishes `ghcr.io/laulj/portfolio:latest`. Run it on a host that
keeps a volume mounted at `/data`, readable and writable for the user `app`. Without one, all data is lost at
every restart. Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. The app expects HTTPS in front of it.

## License

See [LICENSE](LICENSE).
