/** What is loaded from the server, how often, and what a change makes stale. */
import { keepPreviousData, QueryCache, QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, ApiError, type Portfolio } from './api.ts';

const SECOND = 1000;
const MINUTE = 60 * SECOND;

export const queryClient: QueryClient = new QueryClient({
  queryCache: new QueryCache({
    // The session ran out: forget everything, which leads to the sign in page
    onError: (error) => {
      if (error instanceof ApiError && error.status === 401) signedOut();
    },
  }),
  defaultOptions: {
    queries: {
      staleTime: 30 * SECOND,
      // An answer that says "no" will not change by asking again
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
  },
});

export function signedOut() {
  queryClient.setQueryData(['session'], null);
  queryClient.removeQueries({ queryKey: ['mine'] });
}

export const useSession = () => useQuery({ queryKey: ['session'], queryFn: api.session, staleTime: Infinity });

export const useCoins = () => useQuery({ queryKey: ['coins'], queryFn: api.coins, refetchInterval: MINUTE });

export const usePortfolios = () => useQuery({ queryKey: ['mine', 'portfolios'], queryFn: api.portfolios });

export const useTransactions = () => useQuery({ queryKey: ['mine', 'transactions'], queryFn: api.transactions });

export const useSummary = (id: number | undefined) =>
  useQuery({
    queryKey: ['mine', 'summary', id],
    queryFn: () => api.summary(id!),
    enabled: id !== undefined,
    refetchInterval: 30 * SECOND,
  });

export const useHistory = (id: number | undefined) =>
  useQuery({
    queryKey: ['mine', 'history', id],
    queryFn: () => api.history(id!),
    enabled: id !== undefined,
    refetchInterval: 5 * MINUTE,
  });

export const useCoinSearch = (query: string) =>
  useQuery({
    queryKey: ['coin-search', query],
    queryFn: () => api.searchCoins(query),
    enabled: query.length > 1,
    staleTime: 60 * MINUTE,
    placeholderData: keepPreviousData,
  });

/** A change to someone's data. Every figure can depend on it, so all are reloaded. */
export function useChange<Input, Output>(change: (input: Input) => Promise<Output>, done?: (output: Output) => void) {
  const client = useQueryClient();
  return useMutation<Output, Error, Input>({
    mutationFn: change,
    onSuccess: async (output) => {
      // The portfolios first, so that nothing is asked about one that was just deleted
      await client.invalidateQueries({ queryKey: ['mine', 'portfolios'] });
      const kept = client.getQueryData<Portfolio[]>(['mine', 'portfolios'])?.map((portfolio) => portfolio.id);
      await client.invalidateQueries({
        queryKey: ['mine'],
        predicate: ({ queryKey: [, what, id] }) =>
          what !== 'portfolios' && (typeof id !== 'number' || !kept || kept.includes(id)),
      });
      done?.(output);
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 401) signedOut();
    },
  });
}
