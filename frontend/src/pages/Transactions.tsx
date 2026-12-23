import { useState } from 'react';
import { api, type Transaction } from '../api.ts';
import { Confirm } from '../components/Confirm.tsx';
import { Failure, Loading } from '../components/Status.tsx';
import { TransactionForm } from '../components/TransactionForm.tsx';
import { dateTime, money, price, quantity } from '../format.ts';
import { usePortfolios, useTransactions } from '../queries.ts';

const COLUMNS = {
  date: { label: 'Date', value: (tx: Transaction) => tx.created_on, className: '' },
  type: { label: 'Type', value: (tx: Transaction) => tx.type, className: '' },
  coin: { label: 'Coin', value: (tx: Transaction) => tx.symbol, className: '' },
  quantity: { label: 'Quantity', value: (tx: Transaction) => Number(tx.quantity), className: 'number' },
  price: { label: 'Price', value: (tx: Transaction) => Number(tx.price), className: 'number medium' },
  total: { label: 'Total', value: (tx: Transaction) => total(tx), className: 'number' },
};
type Column = keyof typeof COLUMNS;

const total = (tx: Transaction) => Number(tx.quantity) * Number(tx.price);
const name = (tx: Transaction) => `${tx.type === 'B' ? 'purchase' : 'sale'} of ${quantity(tx.quantity)} ${tx.symbol}`;

export function Transactions() {
  const transactions = useTransactions();
  const portfolios = usePortfolios();
  const [sort, setSort] = useState<{ by: Column; down: boolean }>({ by: 'date', down: true });
  const [portfolio, setPortfolio] = useState('');
  const [coin, setCoin] = useState('');
  const [editing, setEditing] = useState<Transaction | 'new' | null>(null);
  const [deleting, setDeleting] = useState<Transaction | null>(null);

  if (transactions.isPending || portfolios.isPending) return <Loading what="your transactions" />;
  if (transactions.isError && !transactions.data) {
    return <Failure error={transactions.error} retry={transactions.refetch} />;
  }

  const names = new Map(portfolios.data?.map((one) => [one.id, one.name]));
  const symbols = [...new Map(transactions.data.map((tx) => [tx.coin_id, tx.symbol]))].sort((a, b) => a[1].localeCompare(b[1]));
  const { value } = COLUMNS[sort.by];
  const shown = transactions.data
    .filter((tx) => (portfolio === '' || tx.portfolios.includes(Number(portfolio))) && (coin === '' || tx.coin_id === coin))
    .sort((a, b) => (value(a) < value(b) ? -1 : value(a) > value(b) ? 1 : 0) * (sort.down ? -1 : 1));

  return (
    <>
      <title>Transactions | Portfolio Tracker</title>
      <div className="heading">
        <h1>Transactions</h1>
        <button type="button" className="button primary" onClick={() => setEditing('new')}>
          Add transaction
        </button>
      </div>
      {transactions.data.length === 0 ? (
        <section className="empty">
          <h2>No transactions yet</h2>
          <p>Add the first coin you bought or sold. You can always edit it later.</p>
        </section>
      ) : (
        <>
          <div className="filters">
            <label>
              Portfolio
              <select value={portfolio} onChange={(event) => setPortfolio(event.target.value)}>
                <option value="">All portfolios</option>
                {portfolios.data?.map((one) => (
                  <option key={one.id} value={one.id}>
                    {one.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Coin
              <select value={coin} onChange={(event) => setCoin(event.target.value)}>
                <option value="">All coins</option>
                {symbols.map(([id, symbol]) => (
                  <option key={id} value={id}>
                    {symbol}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <table className="transactions">
            <caption className="hidden">Your transactions</caption>
            <thead>
              <tr>
                {(Object.keys(COLUMNS) as Column[]).map((by) => (
                  <th
                    key={by}
                    className={COLUMNS[by].className}
                    aria-sort={sort.by === by ? (sort.down ? 'descending' : 'ascending') : undefined}
                  >
                    <button type="button" onClick={() => setSort({ by, down: sort.by === by ? !sort.down : true })}>
                      {COLUMNS[by].label}
                    </button>
                  </th>
                ))}
                <th className="wide">Portfolios</th>
                <th className="wide">Note</th>
                <th>
                  <span className="hidden">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {shown.map((tx) => (
                <tr key={tx.id}>
                  <td>{dateTime(tx.created_on)}</td>
                  <td>{tx.type === 'B' ? 'Bought' : 'Sold'}</td>
                  <td>
                    <strong>{tx.symbol}</strong>
                  </td>
                  <td className="number">{quantity(tx.quantity)}</td>
                  <td className="number medium">{price(Number(tx.price))}</td>
                  <td className="number">{money(total(tx))}</td>
                  <td className="wide">{tx.portfolios.map((id) => names.get(id)).join(', ')}</td>
                  <td className="wide note">{tx.comment}</td>
                  <td className="row-actions">
                    <button type="button" className="link" aria-label={`Edit ${name(tx)}`} onClick={() => setEditing(tx)}>
                      Edit
                    </button>
                    <button type="button" className="link" aria-label={`Delete ${name(tx)}`} onClick={() => setDeleting(tx)}>
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {shown.length === 0 && <p className="status">No transaction matches these filters.</p>}
        </>
      )}
      {editing && (
        <TransactionForm editing={editing === 'new' ? undefined : editing} close={() => setEditing(null)} />
      )}
      {deleting && (
        <Confirm
          title="Delete this transaction?"
          action="Delete transaction"
          change={() => api.deleteTransaction(deleting.id)}
          close={() => setDeleting(null)}
        >
          <p>
            The {name(deleting)} on {dateTime(deleting.created_on)} is removed, and your profit is worked out again. This
            can't be undone.
          </p>
        </Confirm>
      )}
    </>
  );
}
