import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch, ME } from "./test-utils";
import App from "./App";
import { SESSION_ENDED, setBillingEnabledForTest } from "./api";
import { SIGN_IN_PAGES } from "./pages/auth";

let fetchMock: ReturnType<typeof vi.fn>;
const signedOut = () => fetchMock.mockImplementation(async () => reply(401, { error: "not_signed_in", message: "Sign in." }));
const signedIn = () => fetchMock.mockImplementation(async (path: string) =>
  path === "/api/auth/me" ? reply(200, ME) : reply(200, { plans: [], members: [], invitations: [] }));

beforeEach(() => {
  setBillingEnabledForTest(true); // billing pages are tested with the flag on; the flag-off tests set it false
  fetchMock = stubFetch();
  vi.spyOn(console, "warn").mockImplementation(() => {});
});

describe("App routing when signed out", () => {
  it.each(["/", "/billing", "/billing/done", "/settings", "/team", "/billing/mock-checkout"])("sends %s to /login", async (path) => {
    window.history.replaceState({}, "", path);
    signedOut();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
  });

  it("redirects to /login with replaceState, not pushState", async () => {
    window.history.replaceState({}, "", "/billing");
    signedOut();
    const push = vi.spyOn(window.history, "pushState");
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(push).not.toHaveBeenCalled();
  });

  it.each([
    ["/signup", "Start your free trial"],
    ["/forgot-password", "Reset your password"],
    ["/reset-password?token=t", "Choose a new password"],
    ["/accept-invite?token=t", "Join your team"],
    ["/verify-email?token=t", "Confirm your email"],
    ["/privacy", "Privacy notice"],
    ["/terms", "Terms"],
  ])("serves the public page %s without redirecting", async (url, heading) => {
    window.history.replaceState({}, "", url);
    signedOut();
    render(<App />);
    expect(await screen.findByRole("heading", { name: new RegExp(heading, "i") })).toBeTruthy();
    expect(window.location.pathname).toBe(url.split("?")[0]);
  });

  it("serves /help signed out", async () => {
    window.history.replaceState({}, "", "/help");
    signedOut();
    render(<App />);
    expect(await screen.findByText("Is my data shared with other companies?")).toBeTruthy();
    expect(window.location.pathname).toBe("/help");
  });
});

describe("App when signed in", () => {
  it("shows the app shell with the tenant name and nav", async () => {
    window.history.replaceState({}, "", "/billing");
    signedIn();
    render(<App />);
    expect(await screen.findByText("Acme")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Billing" })).toBeTruthy();
    expect(await screen.findByText("Your plan")).toBeTruthy();
  });

  it("an expired session (not_signed_in from any API call) returns to sign-in", async () => {
    window.history.replaceState({}, "", "/billing");
    signedIn();
    render(<App />);
    await screen.findByText("Acme");
    await act(async () => { window.dispatchEvent(new Event(SESSION_ENDED)); });
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(window.location.search).toBe("?reason=session-ended"); // B-11: the sign-in page can say why
    expect(await screen.findByText("Your session ended, please sign in again.")).toBeTruthy();
  });

  it("sign out calls logout then returns to /login", async () => {
    window.history.replaceState({}, "", "/billing");
    signedIn();
    render(<App />);
    fetchMock.mockImplementation(async (path: string) => path === "/api/auth/logout" ? reply(204) : reply(200, { plans: [] }));
    (await screen.findByRole("button", { name: "Sign out" })).click();
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    const logout = fetchMock.mock.calls.find((c) => c[0] === "/api/auth/logout")!;
    expect(logout[1].method).toBe("POST");
    expect(logout[1].headers["X-Requested-With"]).toBe("fetch");
  });

  it("a /me reply that lands after sign-out is dropped (T-397b)", async () => {
    window.history.replaceState({}, "", "/");
    signedIn();
    render(<App />);
    await screen.findByRole("heading", { name: "Tender packs" });
    let lateMe!: (r: Response) => void;
    let logoutDone!: (r: Response) => void;
    fetchMock.mockImplementation((path: string) => {
      if (path === "/api/auth/me") return new Promise<Response>((res) => { lateMe = res; });   // the focus refetch, still in flight
      if (path === "/api/auth/logout") return new Promise<Response>((res) => { logoutDone = res; });
      return Promise.resolve(reply(200, { packs: [] }));
    });
    await act(async () => { window.dispatchEvent(new Event("focus")); });
    screen.getByRole("button", { name: "Sign out" }).click();
    await act(async () => { logoutDone(reply(204)); });
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    await act(async () => { lateMe(reply(200, ME)); });   // the old reply arrives now
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(window.location.pathname).toBe("/login");
  });

  it("the first /me reply landing after a session-ended event is dropped (T-397b)", async () => {
    window.history.replaceState({}, "", "/");
    let lateMe!: (r: Response) => void;
    fetchMock.mockImplementation((path: string) => path === "/api/auth/me" ? new Promise<Response>((res) => { lateMe = res; }) : Promise.resolve(reply(200, {})));
    render(<App />);
    await act(async () => { window.dispatchEvent(new Event(SESSION_ENDED)); });
    await act(async () => { lateMe(reply(200, ME)); });
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
    expect(window.location.pathname).toBe("/login");
  });

  it("a failed sign-out keeps the session and says so", async () => {
    window.history.replaceState({}, "", "/billing");
    signedIn();
    render(<App />);
    fetchMock.mockImplementation(async (path: string) => {
      if (path === "/api/auth/logout") throw new TypeError("Failed to fetch");
      return reply(200, { plans: [] });
    });
    (await screen.findByRole("button", { name: "Sign out" })).click();
    expect((await screen.findByRole("alert")).textContent).toMatch(/couldn't sign you out/i);
    expect(window.location.pathname).toBe("/billing");
  });
});

describe("App routing when signed in (T-87)", () => {
  const signedInWithItems = () => fetchMock.mockImplementation(async (path: string) =>
    path === "/api/auth/me" ? reply(200, ME) : reply(200, { items: [], total: 0 }));

  it.each(["/login", "/signup"])("sends %s to the dashboard", async (path) => {
    window.history.replaceState({}, "", path);
    signedInWithItems();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(screen.queryByRole("heading", { name: "Sign in" })).toBeNull();
    expect(screen.queryByRole("heading", { name: /start your free trial/i })).toBeNull();
  });

  it("redirects /login and /signup with replaceState, not pushState (no Back bounce)", async () => {
    window.history.replaceState({}, "", "/login");
    signedInWithItems();
    const push = vi.spyOn(window.history, "pushState");
    const replace = vi.spyOn(window.history, "replaceState");
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(replace).toHaveBeenCalledWith({}, "", "/");
    expect(push).not.toHaveBeenCalled();
  });

  it("sends a signed-in user on /login?next=/billing to /billing", async () => {
    window.history.replaceState({}, "", "/login?next=/billing");
    signedIn(); // the Billing page needs plans in its replies
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/billing"));
  });

  it("ignores an unsafe ?next= when signed in", async () => {
    window.history.replaceState({}, "", "/login?next=//evil.com");
    signedInWithItems();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/"));
  });

  it.each([...SIGN_IN_PAGES])("sends a signed-in user away from %s (App.tsx signInPage matches SIGN_IN_PAGES)", async (page) => {
    window.history.replaceState({}, "", page);
    signedInWithItems();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(await screen.findByRole("heading", { name: "Tender packs" })).toBeTruthy();
  });

  it.each(["/login?next=/login", "/login?next=/signup", "/signup?next=/login/", "/login?next=%2Flogin%3Fnext%3D%2F%2Fevil.com"])(
    "sends a signed-in user on %s home instead of a blank sign-in page", async (url) => {
      window.history.replaceState({}, "", url);
      signedInWithItems();
      render(<App />);
      await waitFor(() => expect(window.location.pathname).toBe("/"));
      expect(window.location.search).toBe("");
      expect(await screen.findByRole("heading", { name: "Tender packs" })).toBeTruthy(); // the dashboard renders, not a blank page
    });

  it("shows Page not found with a link home for an unknown path, and keeps the URL", async () => {
    window.history.replaceState({}, "", "/does-not-exist");
    signedInWithItems();
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeTruthy();
    expect(window.location.pathname).toBe("/does-not-exist");
    expect(screen.getByRole("link", { name: /go to your tender packs/i }).getAttribute("href")).toBe("/");
  });

  it("still shows the dashboard at /", async () => {
    window.history.replaceState({}, "", "/");
    signedInWithItems();
    render(<App />);
    expect(await screen.findByRole("heading", { name: /tender packs/i })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Page not found" })).toBeNull();
  });
});

describe("App with prices off (billing_enabled false, T-185)", () => {
  beforeEach(() => setBillingEnabledForTest(false));
  const signedInNoBilling = () => fetchMock.mockImplementation(async (path: string) =>
    path === "/api/auth/me" ? reply(200, ME) : reply(200, {}));

  it.each(["/billing", "/billing/done", "/billing/mock-checkout", "/billing/mock-portal"])("%s is Page not found", async (path) => {
    window.history.replaceState({}, "", path);
    signedInNoBilling();
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeTruthy();
    expect(fetchMock.mock.calls.some((c) => String(c[0]).startsWith("/api/billing"))).toBe(false);
  });

  it("shows no trial countdown and no billing words in the privacy notice", async () => {
    window.history.replaceState({}, "", "/privacy");
    signedInNoBilling();
    render(<App />);
    await screen.findByRole("heading", { name: "Privacy notice (DRAFT)" });
    expect(document.body.textContent).not.toMatch(/\bplan\b|bill you|payment provider/i);
    expect(document.body.textContent).toMatch(/tender and evidence documents you upload/);
    expect(document.body.textContent).toMatch(/up to 90 days for the audit trail/);
    expect(document.body.textContent).toMatch(/attests a sentence[^.]*account email[^,]*, the sentence and the source note/);  // T-314 Sec N2
    expect(document.body.textContent).toMatch(/signing account's email address/); // T-314 S4
    expect(document.body.textContent).toMatch(/\(or says the account has since been removed\)/); // T-314b
    expect(document.body.textContent).toMatch(/appendix of the exported file also lists the names of the evidence files and the passages quoted/);
    expect(document.body.textContent).toMatch(/Backups hold deleted data for up to 7 days/); // T-265 S5
    cleanup();
    window.history.replaceState({}, "", "/");
    render(<App />);
    await screen.findByRole("heading", { name: "Tender packs" });
    expect(document.body.textContent).not.toMatch(/free trial:|choose a plan/i);
  });

  it("shows no Billing link, plan or price text on the dashboard", async () => {
    window.history.replaceState({}, "", "/");
    signedInNoBilling();
    render(<App />);
    await screen.findByRole("heading", { name: "Tender packs" });
    expect(screen.queryByRole("link", { name: "Billing" })).toBeNull();
    expect(document.body.textContent).not.toMatch(/£|\bplans?\b|upgrade|pricing|per month/i);
  });
});

describe("App refetches /me on window focus (T-259)", () => {
  const meCalls = () => fetchMock.mock.calls.filter((c) => c[0] === "/api/auth/me").length;
  const unverifiedMe = () => { const m = structuredClone(ME); m.user.email_verified = false; return m; };

  it("unblocks a user who verified in another tab", async () => {
    window.history.replaceState({}, "", "/");
    let current = unverifiedMe();
    fetchMock.mockImplementation(async (path: string) => path === "/api/auth/me" ? reply(200, current) : reply(200, {}));
    render(<App />);
    await screen.findByText(/Please confirm your email address/);
    current = ME;
    await act(async () => { window.dispatchEvent(new Event("focus")); });
    await waitFor(() => expect(screen.queryByText(/Please confirm your email address/)).toBeNull());
  });

  it("keeps the session when the refetch fails with a network error", async () => {
    window.history.replaceState({}, "", "/");
    signedIn();
    render(<App />);
    await screen.findByRole("heading", { name: "Tender packs" });
    const before = meCalls();
    fetchMock.mockImplementation(async () => { throw new TypeError("offline"); });
    await act(async () => { window.dispatchEvent(new Event("focus")); });
    await waitFor(() => expect(fetchMock.mock.calls.length).toBeGreaterThan(before));
    expect(screen.getByRole("heading", { name: "Tender packs" })).toBeTruthy();
    expect(window.location.pathname).toBe("/");
  });

  it("sends the user to /login when the focus refetch gets a 401 (T-263)", async () => {
    window.history.replaceState({}, "", "/");
    signedIn();
    render(<App />);
    await screen.findByRole("heading", { name: "Tender packs" });
    fetchMock.mockImplementation(async () => reply(401, { error: "not_signed_in", message: "Sign in." }));
    await act(async () => { window.dispatchEvent(new Event("focus")); });
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
  });

  it("does not fetch on focus when signed out", async () => {
    window.history.replaceState({}, "", "/login");
    signedOut();
    render(<App />);
    await screen.findByRole("heading", { name: "Sign in" });
    const before = meCalls();
    await act(async () => { window.dispatchEvent(new Event("focus")); });
    expect(meCalls()).toBe(before);
  });
});

describe("B-4: a service outage is not a sign-out", () => {
  const outage = () => screen.findByRole("heading", { name: "We can't reach the service right now" });

  it("shows the outage screen on a 500, keeps the URL, and recovers on Try again", async () => {
    window.history.replaceState({}, "", "/billing");
    fetchMock.mockImplementation(async () => reply(500, { error: "internal_error", message: "x" }));
    render(<App />);
    expect(await outage()).toBeTruthy();
    expect(screen.getByText("Your work is safe. Try again in a minute.")).toBeTruthy();
    expect(window.location.pathname).toBe("/billing");
    expect(screen.queryByRole("heading", { name: "Sign in" })).toBeNull();
    signedIn();
    await act(async () => { screen.getByRole("button", { name: "Try again" }).click(); });
    expect(await screen.findByText("Acme")).toBeTruthy();
    expect(await screen.findByText("Your plan")).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "We can't reach the service right now" })).toBeNull();
    expect(window.location.pathname).toBe("/billing");
  });

  it("shows the outage screen on a 503 and retries by itself every 15 s", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      window.history.replaceState({}, "", "/billing");
      fetchMock.mockImplementation(async () => reply(503, { error: "service_unavailable", message: "down" }));
      render(<App />);
      expect(await outage()).toBeTruthy();
      signedIn();
      await act(async () => { await vi.advanceTimersByTimeAsync(15_100); });
      expect(await screen.findByText("Acme")).toBeTruthy();
    } finally { vi.useRealTimers(); }
  });

  it("shows the outage screen on a network error", async () => {
    window.history.replaceState({}, "", "/");
    fetchMock.mockImplementation(async () => { throw new TypeError("Failed to fetch"); });
    render(<App />);
    expect(await outage()).toBeTruthy();
    expect(window.location.pathname).toBe("/");
  });

  it("still renders public pages during an outage", async () => {
    window.history.replaceState({}, "", "/privacy");
    fetchMock.mockImplementation(async () => reply(500, {}));
    render(<App />);
    expect(await screen.findByRole("heading", { name: /Privacy notice/i })).toBeTruthy();
  });

  it("disables the button and says Checking… while a retry is running", async () => {
    window.history.replaceState({}, "", "/billing");
    fetchMock.mockImplementation(async () => reply(500, {}));
    render(<App />);
    expect(await outage()).toBeTruthy();
    let release: (r: Response) => void = () => {};
    fetchMock.mockImplementation(() => new Promise<Response>((resolve) => { release = resolve; }));
    await act(async () => { screen.getByRole("button", { name: "Try again" }).click(); });
    const busy = screen.getByRole("button", { name: "Checking…" }) as HTMLButtonElement;
    expect(busy.disabled).toBe(true);
    await act(async () => { release(reply(500, {})); });
    expect((await screen.findByRole("button", { name: "Try again" }) as HTMLButtonElement).disabled).toBe(false);
  });

  it("a 401 still goes to /login", async () => {
    window.history.replaceState({}, "", "/billing");
    signedOut();
    render(<App />);
    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
  });
});
