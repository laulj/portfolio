/** How numbers and times are written, everywhere in the app. */

const usd = (options: Intl.NumberFormatOptions) =>
  new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', ...options });

const plain = usd({});
const signed = usd({ signDisplay: 'exceptZero' });
const small = usd({ maximumSignificantDigits: 4 });
const compact = usd({ notation: 'compact', maximumFractionDigits: 1 });
const percentage = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
  signDisplay: 'exceptZero',
});
const amount = new Intl.NumberFormat('en-US', { maximumFractionDigits: 8 });

/** What to show when a figure is not known. */
export const UNKNOWN = '–';

type Known = number | null;

export const money = (value: Known) => (value === null ? UNKNOWN : plain.format(value));
export const change = (value: Known) => (value === null ? UNKNOWN : signed.format(value));
export const large = (value: Known) => (value === null ? UNKNOWN : compact.format(value));
export const percent = (value: Known) => (value === null ? UNKNOWN : `${percentage.format(value)}%`);

/** A price per coin: cents are not enough for the cheap ones. */
export const price = (value: Known) =>
  value === null ? UNKNOWN : Math.abs(value) < 1 && value !== 0 ? small.format(value) : plain.format(value);

export const quantity = (value: string) => amount.format(Number(value));

export type Direction = 'gain' | 'loss' | 'flat';

export const direction = (value: Known): Direction =>
  value === null || Math.abs(value) < 0.005 ? 'flat' : value > 0 ? 'gain' : 'loss';

const pad = (value: number) => String(value).padStart(2, '0');

/** For a datetime-local input, which works in the reader's own time zone. */
export function toInputTime(date: Date): string {
  const day = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return `${day}T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

/** The other way round: the server always gets the exact moment, in UTC. */
export function fromInputTime(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '' : date.toISOString();
}

export const dateTime = (iso: string) =>
  new Date(iso).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' });

export const day = (date: Date) => date.toLocaleDateString('en-GB', { dateStyle: 'medium' });

export const clock = (iso: string) => new Date(iso).toLocaleTimeString('en-GB', { timeStyle: 'short' });
