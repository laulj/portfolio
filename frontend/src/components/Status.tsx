export function Loading({ what }: { what: string }) {
  return (
    <p className="status" role="status">
      Loading {what}…
    </p>
  );
}

export function Failure({ error, retry }: { error: Error; retry: () => unknown }) {
  return (
    <div className="notice loss" role="alert">
      <p>{error.message}</p>
      <button type="button" className="button" onClick={() => void retry()}>
        Try again
      </button>
    </div>
  );
}
