import { useQueryClient } from '@tanstack/react-query';
import { useState, type FormEvent } from 'react';
import { api, ApiError, type Coin, type FoundCoin, type Transaction } from '../api.ts';
import { fromInputTime, toInputTime } from '../format.ts';
import { useChange, useCoins, usePortfolios } from '../queries.ts';
import { CoinPicker } from './CoinPicker.tsx';
import { Dialog } from './Dialog.tsx';
import { Field } from './Field.tsx';

type Props = { editing?: Transaction; portfolio?: number; close: () => void };

/** Adds a transaction, or changes one that is already there. */
export function TransactionForm({ editing, portfolio, close }: Props) {
  const portfolios = usePortfolios();
  const market = useCoins();
  const client = useQueryClient();
  const [type, setType] = useState<'B' | 'S'>(editing?.type ?? 'B');
  const [coin, setCoin] = useState<FoundCoin | null>(() => {
    if (!editing) return null;
    const known = client.getQueryData<Coin[]>(['coins'])?.find((found) => found.id === editing.coin_id);
    return known ?? { id: editing.coin_id, symbol: editing.symbol, name: editing.symbol, image: '' };
  });
  const [price, setPrice] = useState(editing?.price ?? '');
  const save = useChange((body: Parameters<typeof api.saveTransaction>[0]) => api.saveTransaction(body, editing?.id), close);
  const errors = save.error instanceof ApiError ? save.error.fields : {};
  const current = market.data?.find((found) => found.id === coin?.id)?.price;
  const checked = editing?.portfolios ?? (portfolio === undefined ? [] : [portfolio]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name) ?? '').trim();
    save.mutate({
      type,
      coin_id: coin?.id ?? '',
      price: price.trim(),
      quantity: text('quantity'),
      created_on: fromInputTime(text('created_on')),
      portfolios: form.getAll('portfolios').map(Number),
      tx_id: text('tx_id'),
      comment: text('comment'),
    });
  }

  return (
    <Dialog title={editing ? 'Edit transaction' : 'Add transaction'} close={close}>
      <form onSubmit={submit} noValidate>
        <fieldset className="choice">
          <legend>Type</legend>
          {(['B', 'S'] as const).map((value) => (
            <label key={value}>
              <input type="radio" name="type" value={value} checked={type === value} onChange={() => setType(value)} />
              <span>{value === 'B' ? 'Bought' : 'Sold'}</span>
            </label>
          ))}
        </fieldset>
        <CoinPicker chosen={coin} choose={setCoin} errors={errors.coin_id} />
        <div className="pair">
          <Field
            label="Quantity"
            name="quantity"
            inputMode="decimal"
            autoComplete="off"
            defaultValue={editing?.quantity}
            errors={errors.quantity}
          />
          <Field
            label="Price per coin (USD)"
            name="price"
            inputMode="decimal"
            autoComplete="off"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            errors={errors.price}
            hint={
              current != null && (
                <button type="button" className="link" onClick={() => setPrice(String(current))}>
                  Use the current price
                </button>
              )
            }
          />
        </div>
        <Field
          label="Date and time"
          name="created_on"
          type="datetime-local"
          step="1"
          defaultValue={toInputTime(editing ? new Date(editing.created_on) : new Date())}
          errors={errors.created_on}
        />
        <fieldset className="checks">
          <legend>Portfolios</legend>
          {portfolios.data?.map((one) => (
            <label key={one.id}>
              <input
                type="checkbox"
                name="portfolios"
                value={one.id}
                defaultChecked={checked.includes(one.id) || portfolios.data.length === 1}
              />
              {one.name}
            </label>
          ))}
          {errors.portfolios && <p className="error">{errors.portfolios.join(' ')}</p>}
        </fieldset>
        <details open={Boolean(editing?.comment || editing?.tx_id || errors.tx_id)}>
          <summary>Note and transaction ID</summary>
          <Field label="Note" name="comment" defaultValue={editing?.comment} />
          <Field label="Transaction ID" name="tx_id" autoComplete="off" defaultValue={editing?.tx_id} errors={errors.tx_id} />
        </details>
        {save.isError && (
          <p className="error" role="alert">
            {save.error.message}
          </p>
        )}
        <div className="actions">
          <button type="button" className="button" onClick={close}>
            Cancel
          </button>
          <button type="submit" className="button primary" disabled={save.isPending}>
            {editing ? 'Save changes' : 'Add transaction'}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
