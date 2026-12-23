import { useState } from 'react';
import { Link } from 'react-router';
import { Change } from '../components/Change.tsx';
import { CoinName } from '../components/CoinName.tsx';
import { Failure, Loading } from '../components/Status.tsx';
import { large, price, UNKNOWN } from '../format.ts';
import { useCoins } from '../queries.ts';

const PER_PAGE = 50;

export function Overview({ signedIn }: { signedIn: boolean }) {
  const coins = useCoins();
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(0);

  const wanted = query.trim().toLowerCase();
  const found = (coins.data ?? []).filter(
    (coin) => coin.name.toLowerCase().includes(wanted) || coin.symbol.toLowerCase().includes(wanted),
  );
  const pages = Math.max(1, Math.ceil(found.length / PER_PAGE));
  const shown = found.slice(page * PER_PAGE, (page + 1) * PER_PAGE);

  return (
    <>
      <title>Market | Portfolio Tracker</title>
      {!signedIn && (
        <section className="intro">
          <h1>See what you paid for your coins, and what they are worth now</h1>
          <p>Record what you buy and sell. The tracker works out your average cost, your profit and your net worth over time.</p>
          <Link className="button primary" to="/register">
            Create a free account
          </Link>
        </section>
      )}
      <section>
        <div className="heading">
          {signedIn ? <h1>Market</h1> : <h2>Market</h2>}
          <input
            type="search"
            aria-label="Find a coin"
            placeholder="Find a coin"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              setPage(0);
            }}
          />
        </div>
        {coins.isPending ? (
          <Loading what="prices" />
        ) : coins.isError && !coins.data ? (
          <Failure error={coins.error} retry={coins.refetch} />
        ) : (
          <>
            <table className="market">
              <caption className="hidden">The largest coins by market value</caption>
              <thead>
                <tr>
                  <th className="number wide">Rank</th>
                  <th>Coin</th>
                  <th className="number">Price</th>
                  <th className="number">24 hours</th>
                  <th className="number medium">7 days</th>
                  <th className="number medium">Market value</th>
                  <th className="number wide">Traded in 24 hours</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((coin) => (
                  <tr key={coin.id}>
                    <td className="number wide">{coin.rank ?? UNKNOWN}</td>
                    <td>
                      <CoinName coin={coin} />
                    </td>
                    <td className="number">{price(coin.price)}</td>
                    <td className="number">
                      <Change value={coin.change_24h} as="percent" />
                    </td>
                    <td className="number medium">
                      <Change value={coin.change_7d} as="percent" />
                    </td>
                    <td className="number medium">{large(coin.market_cap)}</td>
                    <td className="number wide">{large(coin.volume_24h)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {found.length === 0 && <p className="status">No coin in the top {coins.data.length} matches “{query.trim()}”.</p>}
            {pages > 1 && (
              <nav className="pages" aria-label="Pages">
                <button type="button" className="button" disabled={page === 0} onClick={() => setPage(page - 1)}>
                  Previous
                </button>
                <span>
                  Page {page + 1} of {pages}
                </span>
                <button type="button" className="button" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)}>
                  Next
                </button>
              </nav>
            )}
          </>
        )}
      </section>
    </>
  );
}
