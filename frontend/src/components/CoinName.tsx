import type { FoundCoin } from '../api.ts';

export function CoinName({ coin }: { coin: FoundCoin }) {
  return (
    <span className="coin">
      {coin.image ? <img src={coin.image} alt="" width="28" height="28" loading="lazy" /> : <span className="no-image" />}
      <span>
        <strong>{coin.name}</strong>
        <small>{coin.symbol}</small>
      </span>
    </span>
  );
}
