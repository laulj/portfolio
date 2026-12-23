import type { FormEvent } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, useLocation } from 'react-router';
import { api, ApiError } from '../api.ts';
import { Field } from '../components/Field.tsx';

export function Register() {
  const client = useQueryClient();
  const { state } = useLocation();
  const register = useMutation({
    mutationFn: api.register,
    onSuccess: (user) => client.setQueryData(['session'], user),
  });
  const errors = register.error instanceof ApiError ? register.error.fields : {};

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    register.mutate(new FormData(event.currentTarget));
  }

  return (
    <section className="narrow">
      <title>Create account | Portfolio Tracker</title>
      <h1>Create account</h1>
      <form onSubmit={submit} noValidate>
        <Field
          label="Username"
          name="username"
          autoComplete="username"
          autoCapitalize="none"
          hint="Letters, digits and @ . + - _"
          errors={errors.username}
        />
        <Field label="Email" name="email" type="email" autoComplete="email" hint="Only used for your account" errors={errors.email} />
        <Field
          label="Password"
          name="password1"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters, and not only digits"
          errors={errors.password1}
        />
        <Field label="Repeat password" name="password2" type="password" autoComplete="new-password" errors={errors.password2} />
        <Field label="Profile image (optional)" name="profile_image" type="file" accept="image/*" errors={errors.profile_image} />
        {register.isError && (
          <p className="error" role="alert">
            {register.error.message}
          </p>
        )}
        <button type="submit" className="button primary" disabled={register.isPending}>
          Create account
        </button>
      </form>
      <p>
        Already have an account?{' '}
        <Link to="/login" state={state}>
          Sign in
        </Link>
      </p>
    </section>
  );
}
