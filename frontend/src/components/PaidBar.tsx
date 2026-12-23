import type { Position } from '../api.ts';
import { change, money } from '../format.ts';

/**
 * What a coin cost against what it is worth, on one scale for the whole list.
 *
 * The notch marks what was paid. Past it the bar is a gain; a hatched gap in
 * front of it is a loss. So the length says how much money is in a coin, and the
 * notch how it is doing.
 */
export function PaidBar({ position, scale }: { position: Position; scale: number }) {
  const { cost, value, unrealized } = position;
  const width = (amount: number) => `${scale > 0 ? (amount / scale) * 100 : 0}%`;
  const label =
    value === null
      ? `Paid ${money(cost)}, no price right now`
      : `Paid ${money(cost)}, worth ${money(value)}, ${change(unrealized)}`;
  return (
    <div className="paid-bar" role="img" aria-label={label} title={label}>
      <span className="kept" style={{ width: width(value === null ? cost : Math.min(cost, value)) }} />
      {value !== null && value !== cost && (
        <span className={value > cost ? 'more' : 'less'} style={{ width: width(Math.abs(value - cost)) }} />
      )}
      <span className="notch" style={{ left: width(cost) }} />
    </div>
  );
}
