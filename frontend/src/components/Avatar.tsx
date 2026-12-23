import type { User } from '../api.ts';

export function Avatar({ user, large = false }: { user: User; large?: boolean }) {
  const className = large ? 'avatar large' : 'avatar';
  return user.image ? (
    <img className={className} src={user.image} alt="" />
  ) : (
    <span className={className} aria-hidden="true">
      {user.username.slice(0, 1).toUpperCase()}
    </span>
  );
}
