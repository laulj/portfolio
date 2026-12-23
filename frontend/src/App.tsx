import { lazy, Suspense, type ReactNode } from 'react';
import { Link, Navigate, Route, Routes, useLocation } from 'react-router';
import { Header } from './components/Header.tsx';
import { Failure, Loading } from './components/Status.tsx';
import { Login } from './pages/Login.tsx';
import { Overview } from './pages/Overview.tsx';
import { Profile } from './pages/Profile.tsx';
import { Register } from './pages/Register.tsx';
import { Transactions } from './pages/Transactions.tsx';
import { useSession } from './queries.ts';

// The only page with the chart library, so visitors do not download it
const Dashboard = lazy(() => import('./pages/Dashboard.tsx'));

/** Pages listed here must also be in portfolio/backend/urls.py. */
export function App() {
  const session = useSession();
  return (
    <>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <Header user={session.data ?? null} />
      <main id="main">
        {session.isPending ? (
          <Loading what="your account" />
        ) : session.isError ? (
          <Failure error={session.error} retry={session.refetch} />
        ) : (
          <Suspense fallback={<Loading what="the page" />}>
            <Routes>
              <Route index element={<Overview signedIn={session.data !== null} />} />
              <Route path="dashboard" element={<Private signedIn={session.data !== null}><Dashboard /></Private>} />
              <Route path="transactions" element={<Private signedIn={session.data !== null}><Transactions /></Private>} />
              <Route
                path="profile"
                element={
                  <Private signedIn={session.data !== null}>{session.data && <Profile user={session.data} />}</Private>
                }
              />
              <Route path="login" element={<Visitor signedIn={session.data !== null}><Login /></Visitor>} />
              <Route path="register" element={<Visitor signedIn={session.data !== null}><Register /></Visitor>} />
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        )}
      </main>
      <footer>
        Prices from <a href="https://www.coingecko.com/">CoinGecko</a>, price history from{' '}
        <a href="https://www.binance.com/">Binance</a>. Designed by <a href="https://www.instagram.com/lokjing/">@laulj</a>.
      </footer>
    </>
  );
}

/** Signed in people only. Everyone else signs in first and then comes back. */
function Private({ signedIn, children }: { signedIn: boolean; children: ReactNode }) {
  const { pathname } = useLocation();
  return signedIn ? children : <Navigate to="/login" replace state={{ from: pathname }} />;
}

/** The sign in pages make no sense once signed in, so go to where they lead. */
function Visitor({ signedIn, children }: { signedIn: boolean; children: ReactNode }) {
  const from = (useLocation().state as { from?: string } | null)?.from;
  return signedIn ? <Navigate to={from ?? '/dashboard'} replace /> : children;
}

function NotFound() {
  return (
    <section className="narrow">
      <h1>This page doesn't exist</h1>
      <p>
        <Link to="/">Go to the market overview</Link>
      </p>
    </section>
  );
}
