import type { FormEvent } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { api, ApiError, type User } from '../api.ts';
import { Avatar } from '../components/Avatar.tsx';
import { Field } from '../components/Field.tsx';

const fieldsOf = (error: Error | null) => (error instanceof ApiError ? error.fields : {});

export function Profile({ user }: { user: User }) {
  const client = useQueryClient();
  const save = useMutation({
    mutationFn: api.saveProfile,
    onSuccess: (saved) => client.setQueryData(['session'], saved),
  });
  const password = useMutation({ mutationFn: api.changePassword });
  const errors = fieldsOf(save.error);
  const passwordErrors = fieldsOf(password.error);

  function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    // No file chosen means: keep the image there is
    if ((form.get('profile_image') as File).size === 0) form.delete('profile_image');
    save.mutate(form);
  }

  function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    password.mutate(Object.fromEntries(new FormData(form)), { onSuccess: () => form.reset() });
  }

  return (
    <section className="narrow">
      <title>Profile | Portfolio Tracker</title>
      <h1>Profile</h1>
      <form onSubmit={saveProfile} noValidate>
        <Avatar user={user} large />
        <Field label="Profile image" name="profile_image" type="file" accept="image/*" errors={errors.profile_image} />
        <Field label="Username" name="username" autoComplete="username" defaultValue={user.username} errors={errors.username} />
        <Field label="Email" name="email" type="email" autoComplete="email" defaultValue={user.email} errors={errors.email} />
        <Result mutation={save} done="Profile saved" />
        <button type="submit" className="button primary" disabled={save.isPending}>
          Save profile
        </button>
      </form>
      <h2>Password</h2>
      <form onSubmit={changePassword} noValidate>
        <Field
          label="Current password"
          name="old_password"
          type="password"
          autoComplete="current-password"
          errors={passwordErrors.old_password}
        />
        <Field
          label="New password"
          name="new_password1"
          type="password"
          autoComplete="new-password"
          errors={passwordErrors.new_password1}
        />
        <Field
          label="Repeat new password"
          name="new_password2"
          type="password"
          autoComplete="new-password"
          errors={passwordErrors.new_password2}
        />
        <Result mutation={password} done="Password changed" />
        <button type="submit" className="button primary" disabled={password.isPending}>
          Change password
        </button>
      </form>
    </section>
  );
}

function Result({ mutation, done }: { mutation: { isSuccess: boolean; error: Error | null }; done: string }) {
  if (mutation.error) {
    return (
      <p className="error" role="alert">
        {mutation.error.message}
      </p>
    );
  }
  return mutation.isSuccess ? <p role="status">{done}</p> : null;
}
