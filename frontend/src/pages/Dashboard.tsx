import { useState } from 'react';
import { api, type Portfolio, type Summary } from '../api.ts';
import { Change } from '../components/Change.tsx';
import { CoinName } from '../components/CoinName.tsx';
import { Confirm } from '../components/Confirm.tsx';
import { PaidBar } from '../components/PaidBar.tsx';
import { PortfolioName } from '../components/PortfolioName.tsx';
import { Failure, Loading } from '../components/Status.tsx';
import { TransactionForm } from '../components/TransactionForm.tsx';
import { WorthChart } from '../components/WorthChart.tsx';
import { change, clock, direction, money, percent, price, quantity } from '../format.ts';
import { useHistory, usePortfolios, useSummary } from '../queries.ts';

type Open = 'transaction' | 'new' | 'rename' | null;

export default function Dashboard() {
  const portfolios = usePortfolios();
  const [chosen, setChosen] = useState<number>();
  const [open, setOpen] = useState<Open>(null);
  const [deleting, setDeleting] = useState<Portfolio>();

  // The chosen one, unless it was deleted or nothing was chosen yet
  const portfolio = portfolios.data?.find((one) => one.id === chosen) ?? portfolios.data?.[0];
  const summary = useSummary(portfolio?.id);
  const history = useHistory(portfolio?.id);

  if (portfolios.isPending) return <Loading what="your portfolios" />;
  if (portfolios.isError) return <Failure error={portfolios.error} retry={portfolios.refetch} />;

  return (
    <>
      <title>Dashboard | Portfolio Tracker</title>
      <div className="heading">
        <h1 className="hidden">Dashboard</h1>
        <div className="switch" role="group" aria-label="Portfolio">
          {portfolios.data.map((one) => (
            <button key={one.id} type="button" aria-pressed={one.id === portfolio?.id} onClick={() => setChosen(one.id)}>
              {one.name}
            </button>
          ))}
          <button type="button" className="link" onClick={() => setOpen('new')}>
            New portfolio
          </button>
        </div>
        {portfolio && (
          <button type="button" className="button primary" onClick={() => setOpen('transaction')}>
            Add transaction
          </button>
        )}
      </div>

      {!portfolio ? (
        <p className="status">You have no portfolio yet. Create one to start recording transactions.</p>
      ) : summary.isPending ? (
        <Loading what={portfolio.name} />
      ) : summary.isError && !summary.data ? (
        <Failure error={summary.error} retry={summary.refetch} />
      ) : !summary.data.has_transactions ? (
        <section className="empty">
          <h2>Nothing in {portfolio.name} yet</h2>
          <p>Add the first coin you bought. Your net worth and profit show up here right away.</p>
        </section>
      ) : (
        <>
          <Worth summary={summary.data} />
          {history.isError && !history.data ? (
            <Failure error={history.error} retry={history.refetch} />
          ) : history.data ? (
            <WorthChart key={portfolio.id} points={history.data} />
          ) : (
            <Loading what="the chart" />
          )}
          <Holdings summary={summary.data} />
        </>
      )}

      {portfolio && (
        <div className="manage">
          <button type="button" className="link" onClick={() => setOpen('rename')}>
            Rename {portfolio.name}
          </button>
          {portfolios.data.length > 1 && (
            <button type="button" className="link" onClick={() => setDeleting(portfolio)}>
              Delete {portfolio.name}
            </button>
          )}
        </div>
      )}

      {open === 'transaction' && <TransactionForm portfolio={portfolio?.id} close={() => setOpen(null)} />}
      {open === 'new' && <PortfolioName close={() => setOpen(null)} saved={(added) => setChosen(added.id)} />}
      {open === 'rename' && <PortfolioName editing={portfolio} close={() => setOpen(null)} />}
      {deleting && (
        <Confirm
          title={`Delete ${deleting.name}?`}
          action="Delete portfolio"
          change={() => api.deletePortfolio(deleting.id)}
          close={() => setDeleting(undefined)}
        >
          <p>Its transactions are deleted too, except the ones that are also in another portfolio. This can't be undone.</p>
        </Confirm>
      )}
    </>
  );
}

function Worth({ summary }: { summary: Summary }) {
  const { unrealized, cost, realized, unpriced } = summary;
  const way = direction(unrealized);
  return (
    <section className="worth" aria-label="Net worth">
      <p className="figure">{money(summary.net_worth)}</p>
      <p>
        {summary.positions.length === 0 ? (
          'You have sold everything in this portfolio.'
        ) : way === 'flat' ? (
          <>The same as the {money(cost)} you paid.</>
        ) : (
          <>
            <strong className={way}>
              {change(unrealized)} ({percent(summary.unrealized_percent)})
            </strong>{' '}
            on the {money(cost)} you paid.
          </>
        )}{' '}
        {direction(realized) !== 'flat' && (
          <>
            Sales so far made <strong className={direction(realized)}>{change(realized)}</strong>.
          </>
        )}
      </p>
      {unpriced.length > 0 && (
        <p className="notice">No price for {unpriced.join(', ')} right now, so the totals leave {unpriced.length > 1 ? 'them' : 'it'} out.</p>
      )}
      {summary.prices_are_old && summary.prices_from && (
        <p className="notice">New prices aren't coming in. These are from {clock(summary.prices_from)}.</p>
      )}
    </section>
  );
}

function Holdings({ summary }: { summary: Summary }) {
  const { positions } = summary;
  if (positions.length === 0) return null;
  const scale = Math.max(...positions.map((position) => Math.max(position.cost, position.value ?? 0)));
  return (
    <section>
      <div className="heading">
        <h2>Holdings</h2>
        <p className="legend">
          <span className="paid-bar" aria-hidden="true">
            <span className="kept" style={{ width: '50%' }} />
            <span className="more" style={{ width: '50%' }} />
            <span className="notch" style={{ left: '50%' }} />
          </span>
          The notch marks what you paid
        </p>
      </div>
      <table className="holdings">
        <caption className="hidden">Your coins in {summary.portfolio.name}</caption>
        <thead>
          <tr>
            <th>Coin</th>
            <th className="number medium">Quantity</th>
            <th className="number medium">Average cost</th>
            <th className="number medium">Price</th>
            <th className="bar">Paid and worth</th>
            <th className="number">Value</th>
            <th className="number">Profit</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((position) => (
            <tr key={position.coin.id}>
              <td>
                <CoinName coin={position.coin} />
              </td>
              <td className="number medium">{quantity(position.quantity)}</td>
              <td className="number medium">{price(position.average_cost)}</td>
              <td className="number medium">{price(position.coin.price)}</td>
              <td className="bar">
                <PaidBar position={position} scale={scale} />
              </td>
              <td className="number">{money(position.value)}</td>
              <td className="number">
                <Change value={position.unrealized} as="money" />
                <small>
                  <Change value={position.unrealized_percent} as="percent" />
                </small>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
