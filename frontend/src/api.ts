/** Every request to the server, and the shape of what comes back. */

export type User = { username: string; email: string; image: string | null };
export type Portfolio = { id: number; name: string };
export type FoundCoin = { id: string; symbol: string; name: string; image: string };
export type Coin = FoundCoin & {
  rank: number | null;
  price: number | null;
  market_cap: number | null;
  volume_24h: number | null;
  change_24h: number | null;
  change_7d: number | null;
};
export type Position = {
  coin: Coin;
  quantity: string;
  average_cost: number;
  cost: number;
  value: number | null;
  unrealized: number | null;
  unrealized_percent: number | null;
};
export type Summary = {
  portfolio: Portfolio;
  has_transactions: boolean;
  net_worth: number;
  cost: number;
  unrealized: number;
  unrealized_percent: number | null;
  realized: number;
  positions: Position[];
  unpriced: string[];
  prices_from: string | null;
  prices_are_old: boolean;
};
export type Point = { time: number; value: number; cost: number };
export type Transaction = {
  id: number;
  type: 'B' | 'S';
  coin_id: string;
  symbol: string;
  price: string;
  quantity: string;
  tx_id: string;
  comment: string;
  created_on: string;
  portfolios: number[];
};
export type TransactionInput = Omit<Transaction, 'id' | 'symbol'>;

export class ApiError extends Error {
  readonly status: number;
  readonly fields: Record<string, string[]>;

  constructor(message: string, status: number, fields: Record<string, string[]> = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

/** Django refuses a change without this token, which it keeps in a cookie. */
const csrfToken = () => document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? '';

async function request<T>(method: string, path: string, body?: object | FormData): Promise<T> {
  const headers: Record<string, string> = { accept: 'application/json' };
  if (method !== 'GET') headers['X-CSRFToken'] = csrfToken();
  if (body && !(body instanceof FormData)) headers['content-type'] = 'application/json';

  let response: Response;
  try {
    response = await fetch(`/api/${path}`, {
      method,
      headers,
      body: body instanceof FormData ? body : body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError("The server can't be reached. Check your connection and try again.", 0);
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    throw new ApiError(data?.error ?? 'Something went wrong on the server. Try again.', response.status, data?.fields);
  }
  return data as T;
}

export const api = {
  session: () => request<{ user: User | null }>('GET', 'session').then((data) => data.user),
  signIn: (username: string, password: string) =>
    request<{ user: User }>('POST', 'login', { username, password }).then((data) => data.user),
  signOut: () => request<void>('POST', 'logout'),
  register: (form: FormData) => request<{ user: User }>('POST', 'register', form).then((data) => data.user),
  saveProfile: (form: FormData) => request<{ user: User }>('POST', 'profile', form).then((data) => data.user),
  changePassword: (body: object) => request<void>('POST', 'password', body),

  portfolios: () => request<{ portfolios: Portfolio[] }>('GET', 'portfolios').then((data) => data.portfolios),
  addPortfolio: (name: string) => request<Portfolio>('POST', 'portfolios', { name }),
  renamePortfolio: (id: number, name: string) => request<Portfolio>('PUT', `portfolios/${id}`, { name }),
  deletePortfolio: (id: number) => request<void>('DELETE', `portfolios/${id}`),
  summary: (id: number) => request<Summary>('GET', `portfolios/${id}/summary`),
  history: (id: number) => request<{ points: Point[] }>('GET', `portfolios/${id}/history`).then((data) => data.points),

  transactions: () =>
    request<{ transactions: Transaction[] }>('GET', 'transactions').then((data) => data.transactions),
  saveTransaction: (body: TransactionInput, id?: number) =>
    id === undefined
      ? request<Transaction>('POST', 'transactions', body)
      : request<Transaction>('PUT', `transactions/${id}`, body),
  deleteTransaction: (id: number) => request<void>('DELETE', `transactions/${id}`),

  coins: () => request<{ coins: Coin[] }>('GET', 'coins').then((data) => data.coins),
  searchCoins: (query: string) =>
    request<{ coins: FoundCoin[] }>('GET', `coins/search?q=${encodeURIComponent(query)}`).then((data) => data.coins),
};
