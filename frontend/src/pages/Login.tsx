import type { FormEvent } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router';
import { api } from '../api.ts';
import { Field } from '../components/Field.tsx';

export function Login() {
  const client = useQueryClient();
  const { state } = useLocation();
  const signIn = useMutation({
    mutationFn: (form: FormData) => api.signIn(String(form.get('username')), String(form.get('password'))),
    // App.tsx sees the new session and opens the page that was asked for
    onSuccess: (user) => client.setQueryData(['session'], user),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    signIn.mutate(new FormData(event.currentTarget));
  }

  return (
    <section className="narrow">
      <title>Sign in | Portfolio Tracker</title>
      <h1>Sign in</h1>
      <form onSubmit={submit}>
        <Field label="Username" name="username" autoComplete="username" autoCapitalize="none" required />
        <Field label="Password" name="password" type="password" autoComplete="current-password" required />
        {signIn.isError && (
          <p className="error" role="alert">
            {signIn.error.message}
          </p>
        )}
        <button type="submit" className="button primary" disabled={signIn.isPending}>
          Sign in
        </button>
      </form>
      <p>
        New here?{' '}
        <Link to="/register" state={state}>
          Create an account
        </Link>
      </p>
    </section>
  );
}
