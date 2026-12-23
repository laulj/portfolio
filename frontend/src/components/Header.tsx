import { Link, NavLink, useNavigate } from 'react-router';
import { api, type User } from '../api.ts';
import { signedOut } from '../queries.ts';
import { Avatar } from './Avatar.tsx';

export function Header({ user }: { user: User | null }) {
  const navigate = useNavigate();

  async function signOut() {
    await api.signOut();
    // Leave the private page first, or it would ask to sign in again
    await navigate('/');
    signedOut();
  }

  return (
    <header className="top">
      <Link className="brand" to="/">
        <svg viewBox="0 0 34 16" width="34" height="16" aria-hidden="true">
          <path className="paid" d="M0 4h18v8H0z" />
          <path className="gain" d="M18 4h16v8H18z" />
          <path className="notch" d="M16.5 0h3v16h-3z" />
        </svg>
        Portfolio Tracker
      </Link>
      <nav aria-label="Main">
        <NavLink to="/" end>
          Market
        </NavLink>
        {user ? (
          <>
            <NavLink to="/dashboard">Dashboard</NavLink>
            <NavLink to="/transactions">Transactions</NavLink>
          </>
        ) : null}
      </nav>
      <div className="account">
        {user ? (
          <>
            <NavLink to="/profile" className="person">
              <Avatar user={user} />
              <span>{user.username}</span>
            </NavLink>
            <button type="button" className="link" onClick={signOut}>
              Sign out
            </button>
          </>
        ) : (
          <>
            <NavLink to="/login">Sign in</NavLink>
            <Link className="button primary" to="/register">
              Create account
            </Link>
          </>
        )}
      </div>
    </header>
  );
}
