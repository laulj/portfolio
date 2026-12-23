import { change, direction, percent } from '../format.ts';

/** A gain or a loss: always with its sign, so the colour is never the only cue. */
export function Change({ value, as }: { value: number | null; as: 'money' | 'percent' }) {
  return <span className={direction(value)}>{as === 'money' ? change(value) : percent(value)}</span>;
}
