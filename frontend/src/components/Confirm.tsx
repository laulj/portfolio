import type { ReactNode } from 'react';
import { useChange } from '../queries.ts';
import { Dialog } from './Dialog.tsx';

type Props = { title: string; action: string; change: () => Promise<unknown>; close: () => void; children: ReactNode };

/** Asks once before something is deleted, and says so when it did not work. */
export function Confirm({ title, action, change, close, children }: Props) {
  const mutation = useChange<void, unknown>(change, close);
  return (
    <Dialog title={title} close={close}>
      {children}
      {mutation.isError && (
        <p className="error" role="alert">
          {mutation.error.message}
        </p>
      )}
      <div className="actions">
        <button type="button" className="button" onClick={close}>
          Keep it
        </button>
        <button type="button" className="button danger" disabled={mutation.isPending} onClick={() => mutation.mutate()}>
          {action}
        </button>
      </div>
    </Dialog>
  );
}
