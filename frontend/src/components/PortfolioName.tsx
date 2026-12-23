import type { FormEvent } from 'react';
import { api, ApiError, type Portfolio } from '../api.ts';
import { useChange } from '../queries.ts';
import { Dialog } from './Dialog.tsx';
import { Field } from './Field.tsx';

type Props = { editing?: Portfolio; close: () => void; saved?: (portfolio: Portfolio) => void };

export function PortfolioName({ editing, close, saved }: Props) {
  const save = useChange(
    (name: string) => (editing ? api.renamePortfolio(editing.id, name) : api.addPortfolio(name)),
    (portfolio) => {
      saved?.(portfolio);
      close();
    },
  );

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    save.mutate(String(new FormData(event.currentTarget).get('name')));
  }

  return (
    <Dialog title={editing ? 'Rename portfolio' : 'New portfolio'} close={close}>
      <form onSubmit={submit} noValidate>
        <Field
          label="Name"
          name="name"
          autoFocus
          autoComplete="off"
          defaultValue={editing?.name}
          hint="Letters, digits and @ . + - _ without spaces"
          errors={save.error instanceof ApiError ? (save.error.fields.name ?? [save.error.message]) : undefined}
        />
        <div className="actions">
          <button type="button" className="button" onClick={close}>
            Cancel
          </button>
          <button type="submit" className="button primary" disabled={save.isPending}>
            {editing ? 'Save name' : 'Create portfolio'}
          </button>
        </div>
      </form>
    </Dialog>
  );
}
