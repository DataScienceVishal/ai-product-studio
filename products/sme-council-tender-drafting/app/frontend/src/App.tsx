import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { api, ApiError, isBillingEnabled, SESSION_ENDED, type Me } from "./api";
import { Billing, BillingDone, Dashboard, Help, MockCheckout, MockPortal, Settings } from "./pages/app";
import { Privacy, Terms } from "./pages/legal";
import { Welcome } from "./pages/welcome";
import { ForgotPassword, ResetPassword, safeNext, SignIn, SignUp, VerifyEmail } from "./pages/auth";
import { AcceptInvite, Team } from "./pages/team";
import { ChecklistPage, CoveragePage, DraftPage, EvidencePage, PackPage, PacksPage } from "./pages/tender";
import { Alert, Link, navigate, usePath } from "./ui";

const PUBLIC = new Set(["/login", "/signup", "/forgot-password", "/reset-password", "/accept-invite", "/verify-email", "/help", "/privacy", "/terms", "/welcome"]);

export default function App() {
  const path = usePath();
  const [me, setMe] = useState<Me | null | undefined>(undefined); // undefined = still loading

  // B-4: only a 401 means "signed out". Any other failure of the session check (5xx, network, timeout) is an
  // outage: keep the person where they are and offer a retry instead of showing the sign-in form.
  const [outage, setOutage] = useState(false);
  const signedOutAt = useRef(0); // bumped on sign-out: a /me reply that started before it is dropped
  const refresh = useCallback(async () => {
    const started = signedOutAt.current;
    try {
      const next = await api<Me>("/api/auth/me");
      if (started !== signedOutAt.current) return;
      setMe(next);
      setOutage(false);
    } catch (err) {
      if (started !== signedOutAt.current) return;
      if (err instanceof ApiError && err.status === 401) { setOutage(false); setMe(null); return; }
      console.warn("couldn't load the session", err);
      setMe((prev) => (prev ? prev : undefined)); // a session we already had is kept; otherwise still unknown
      setOutage(true);
    }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  const retrying = useRef(false);
  const [checking, setChecking] = useState(false);
  const tryAgain = useCallback(async () => {
    if (retrying.current) return;
    retrying.current = true;
    setChecking(true);
    try { await refresh(); } finally { retrying.current = false; setChecking(false); }
  }, [refresh]);
  const outageScreen = me === undefined && outage;
  useEffect(() => { // quiet automatic retry only while the outage screen is up
    if (!outageScreen) return;
    const timer = setInterval(() => { void tryAgain(); }, 15_000);
    return () => clearInterval(timer);
  }, [outageScreen, tryAgain]);
  // Quiet refetch for focus and 403s: keeps the current session on a network blip (only a 401 ends it).
  const refreshQuiet = useCallback(async () => {
    try {
      const next = await api<Me>("/api/auth/me");
      setMe((prev) => (prev ? next : prev)); // a reply that lands after sign-out must not restore the session
    } catch (err) { if (err instanceof ApiError && err.status === 401) setMe(null); }
  }, []);
  const signedIn = !!me;
  useEffect(() => { // a user who verified their email in another tab gets unblocked when they come back to this one
    if (!signedIn) return;
    const onFocus = () => { void refreshQuiet(); };
    window.addEventListener("focus", onFocus);
    return () => window.removeEventListener("focus", onFocus);
  }, [signedIn, refreshQuiet]);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => { // any 401 from the API (expired session, removed member) ends the session here too
    const ended = () => { signedOutAt.current += 1; setOutage(false); setMe(null); navigate("/login?reason=session-ended"); };
    window.addEventListener(SESSION_ENDED, ended);
    return () => window.removeEventListener(SESSION_ENDED, ended);
  }, []);

  useEffect(() => {
    if (me === null && !PUBLIC.has(path)) navigate("/login", true);
  }, [me, path]);

  // Keep in step with SIGN_IN_PAGES in pages/auth.tsx (App.test.tsx checks it). Written as === so test_spa.py can read the routes.
  const signInPage = path === "/login" || path === "/signup";
  useEffect(() => {
    if (me && signInPage) navigate(safeNext(), true); // (honours ?next=) already signed in: the sign-in and sign-up forms have nothing to offer
  }, [me, signInPage]);

  if (me === undefined && outage) {
    if (path === "/welcome") return <Shell><Welcome /></Shell>;
    if (path === "/privacy" || path === "/terms" || path === "/help") {
      return <Shell>{path === "/privacy" ? <Privacy /> : path === "/terms" ? <Terms /> : <Help />}</Shell>;
    }
    if (!PUBLIC.has(path)) return <Outage onRetry={() => void tryAgain()} checking={checking} />;
  }
  if (me === undefined && !outage) return <p className="p-8 text-slate-600">Loading…</p>;
  if (me && signInPage) return null; // one frame only: the effect above replaces the URL, and safeNext() never returns a sign-in page

  if (path === "/signup") return <SignUp onSignedIn={setMe} />;
  if (path === "/login") return <SignIn onSignedIn={setMe} />;
  if (path === "/forgot-password") return <ForgotPassword />;
  if (path === "/reset-password") return <ResetPassword />;
  if (path === "/accept-invite") return <AcceptInvite onSignedIn={setMe} />;
  if (path === "/verify-email") return <VerifyEmail me={me ?? null} onVerified={refresh} />;
  if (path === "/welcome") return <Shell me={me ?? undefined}><Welcome /></Shell>;
  if (path === "/privacy" || path === "/terms" || (!me && path === "/help")) {
    return <Shell me={me ?? undefined}>{path === "/privacy" ? <Privacy /> : path === "/terms" ? <Terms /> : <Help />}</Shell>;
  }
  if (!me) return null;

  const signOut = async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      signedOutAt.current += 1;
      setOutage(false);
      setMe(null);
      navigate("/login");
    } catch {
      setNotice("We couldn't sign you out. Check your connection and try again."); // the cookie is still valid
    }
  };

  const billing = isBillingEnabled(); // false for the tender app: no plans, prices or upgrade pages
  return (
    <Shell me={me} onSignOut={signOut}>
      {notice && <div className="mb-4"><Alert>{notice}</Alert></div>}
      {billing && path === "/billing" ? <Billing me={me} refresh={refresh} />
        : billing && path === "/billing/done" ? <BillingDone me={me} refresh={refresh} />
        : billing && path === "/billing/mock-checkout" ? <MockCheckout refresh={refresh} />
        : billing && path === "/billing/mock-portal" ? <MockPortal />
        : path === "/settings" ? <Settings me={me} onDeleted={() => setMe(null)} />
        : path === "/team" ? <Team me={me} />
        : path === "/packs" ? <PacksPage me={me} />
        : path === "/pack" ? <PackPage me={me} onMeStale={refreshQuiet} />
        : path === "/checklist" ? <ChecklistPage />
        : path === "/evidence" ? <EvidencePage me={me} />
        : path === "/draft" ? <DraftPage me={me} onMeStale={refreshQuiet} />
        : path === "/coverage" ? <CoveragePage me={me} />
        : path === "/help" ? <Help />
        : path === "/" ? <Dashboard me={me} />
        : <NotFound />}
    </Shell>
  );
}

function Outage({ onRetry, checking }: { onRetry: () => void; checking: boolean }) {
  return (
    <main className="mx-auto max-w-xl p-8" role="alert">
      <h1 className="text-2xl font-bold text-slate-900">We can't reach the service right now</h1>
      <p className="mt-2 text-slate-600">Your work is safe. Try again in a minute.</p>
      <button type="button" onClick={onRetry} disabled={checking} className="mt-4 rounded bg-slate-900 px-4 py-2 font-semibold text-white disabled:opacity-60">{checking ? "Checking…" : "Try again"}</button>
    </main>
  );
}

function NotFound() {
  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900">Page not found</h1>
      <p className="mt-2 text-slate-600">There is nothing at this address.</p>
      <p className="mt-4"><Link to="/">Go to your tender packs</Link></p>
    </div>
  );
}

function Shell({ me, onSignOut, children }: { me?: Me; onSignOut?: () => void; children: ReactNode }) {
  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <nav className="mx-auto flex max-w-4xl flex-wrap items-center gap-4 px-4 py-3" aria-label="Main">
          <Link to="/" className="font-bold text-slate-900">Tender drafting</Link>
          {me && <>
            <Link to="/packs">Tender packs</Link>
            <Link to="/evidence">Evidence</Link>
            <Link to="/team">Team</Link>
            {isBillingEnabled() && <Link to="/billing">Billing</Link>}
            <Link to="/settings">Settings</Link>
          </>}
          <Link to="/help">Help</Link>
          {me && (
            <span className="ml-auto flex min-w-0 max-w-full flex-wrap items-center gap-3 text-sm text-slate-600">
              <span className="min-w-0 wrap-anywhere" data-testid="tenant-name">{me.tenant.name}</span>
              <button className="rounded-md border border-slate-300 px-3 py-1 hover:bg-slate-100" onClick={onSignOut}>Sign out</button>
            </span>
          )}
        </nav>
      </header>
      <main className="mx-auto max-w-4xl px-4 py-8">{children}</main>
    </div>
  );
}
