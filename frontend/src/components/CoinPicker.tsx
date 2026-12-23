import { useDeferredValue, useId, useState, type KeyboardEvent } from 'react';
import type { FoundCoin } from '../api.ts';
import { useCoinSearch } from '../queries.ts';
import { CoinName } from './CoinName.tsx';

type Props = { chosen: FoundCoin | null; choose: (coin: FoundCoin | null) => void; errors?: string[] };

/** Search for a coin by name or symbol, with the mouse or the arrow keys. */
export function CoinPicker({ chosen, choose, errors }: Props) {
  const id = useId();
  const [query, setQuery] = useState('');
  const [marked, setMarked] = useState(0);
  const wanted = useDeferredValue(query.trim());
  const search = useCoinSearch(wanted);
  const found = wanted.length > 1 ? (search.data ?? []) : [];

  if (chosen) {
    return (
      <div className="field">
        <span className="label">Coin</span>
        <div className="chosen">
          <CoinName coin={chosen} />
          <button type="button" className="link" onClick={() => choose(null)}>
            Change coin
          </button>
        </div>
        {errors && <p className="error">{errors.join(' ')}</p>}
      </div>
    );
  }

  function onKeyDown(event: KeyboardEvent) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      const step = event.key === 'ArrowDown' ? 1 : -1;
      setMarked((marked + step + found.length) % Math.max(found.length, 1));
    } else if (event.key === 'Enter') {
      event.preventDefault();
      const coin = found[marked];
      if (coin) choose(coin);
    }
  }

  return (
    <div className="field picker">
      <label htmlFor={id}>Coin</label>
      <input
        id={id}
        role="combobox"
        aria-expanded={found.length > 0}
        aria-controls={`${id}-list`}
        aria-activedescendant={found[marked] ? `${id}-${found[marked].id}` : undefined}
        aria-invalid={errors ? true : undefined}
        aria-describedby={errors ? `${id}-error` : undefined}
        autoComplete="off"
        autoFocus
        placeholder="Name or symbol, such as Bitcoin"
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          setMarked(0);
        }}
        onKeyDown={onKeyDown}
      />
      <ul id={`${id}-list`} role="listbox" aria-label="Coins" hidden={found.length === 0}>
        {found.map((coin, index) => (
          <li
            key={coin.id}
            id={`${id}-${coin.id}`}
            role="option"
            aria-selected={index === marked}
            onPointerEnter={() => setMarked(index)}
            onClick={() => choose(coin)}
          >
            <CoinName coin={coin} />
          </li>
        ))}
      </ul>
      {search.isError && <p className="error">{search.error.message}</p>}
      {search.isSuccess && !search.isPlaceholderData && wanted.length > 1 && found.length === 0 && (
        <p className="hint">No coin matches “{wanted}”.</p>
      )}
      {errors && (
        <p className="error" id={`${id}-error`}>
          {errors.join(' ')}
        </p>
      )}
    </div>
  );
}
