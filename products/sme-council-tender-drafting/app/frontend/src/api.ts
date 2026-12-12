// Small API client: same-origin cookies, the CSRF header on every request, friendly errors.

export type Me = {
  user: { id: string; email: string; role: string; email_verified: boolean; email_verification_required: boolean };
  tenant: { id: string; name: string };
  subscription: { plan: string; status: string; offer: string | null; trial_ends_at: string | null; current_period_end: string | null };
};

export type Plan = { id: string; name: string; price_pence: number; currency: string; interval: string; ai_monthly_tokens: number };
/** T-94: while billing is mock or Stripe test mode, every plan uses the free-trial AI allowance. */
export type AiAllowance = { trial_sized: boolean; monthly_tokens: number; daily_tokens: number | null };

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public fields: { field: string; problem: string }[] = []) {
    super(message);
  }
}

/** Plain names for the fields users type (mirrors FIELD_LABELS in backend/app/errors.py). */
const FIELD_LABELS: Record<string, string> = {
  company_name: "Company name", title: "Pack title", buyer: "Buyer", q: "Search", email: "Email", password: "Password",
  text: "Text", word_limit: "Word limit", name: "Name",
};

/** An error body must be an object: JSON `null` (or a bare number or string) is treated like an empty body, so the
 * caller shows "Something went wrong." instead of a TypeError being reported as a network failure. */
function asObject(value: unknown): any {
  return value !== null && typeof value === "object" ? value : {};
}

/** A label for a field path: known names first, else humanized ("items.0.text" -> "Item text"). "" when there is no name. */
export function fieldLabel(field: string): string {
  if (Object.hasOwn(FIELD_LABELS, field)) return FIELD_LABELS[field]; // own keys only: never "constructor" etc.
  const parts = field.split(".");
  const words: string[] = [];
  parts.forEach((part, i) => {
    if (!part || /^\d+$/.test(part)) return;
    const next = parts[i + 1];
    words.push((next !== undefined && /^\d+$/.test(next) && part.length > 1 && part.endsWith("s") ? part.slice(0, -1) : part).replace(/_/g, " "));
  });
  const text = words.join(" ").trim();
  return text ? text[0].toUpperCase() + text.slice(1) : "";
}

/** One field problem in plain words. The server's own sentences (finished sentences ending in a full stop)
 *  pass through; raw validator text such as "Field required" gets the field label in front, or "Some fields need fixing."
 *  when no label can be built. */
function problemText(field: string, problem: string): string {
  if (/[.!?]$/.test(problem)) return problem; // already a finished sentence from the server
  const label = fieldLabel(field);
  // A min-length error from the validator ("String should have at least 1 character"): one at-least-1 means "empty".
  const tooShort = /^(?:String|List|Value|Set|Tuple) should have at least (\d+) (?:character|item|element)s?$/i.exec(problem);
  if (tooShort) {
    const subject = label || "This field";
    if (tooShort[1] === "1") return `${subject} can't be empty.`;
    return `${subject} is too short (at least ${tooShort[1]} ${/^String/i.test(problem) ? "characters" : "items"}).`;
  }
  if (label && problem.toLowerCase().includes(label.toLowerCase())) return problem;
  return label ? `${label}: ${problem}` : "Some fields need fixing.";
}

/** One readable message for an error: the field problems (each once) when the server named fields, else its message. */
export function apiErrorMessage(err: ApiError): string {
  const problems = [...new Set((err.fields ?? []).filter((f) => f.problem.trim()).map((f) => problemText(f.field ?? "", f.problem.trim())))];
  return problems.length ? problems.join(" ") : err.message;
}

// The browser's abort comes from the server (GET /api/config, FRONTEND_TIMEOUT_SECONDS), read once at startup, so the
// startup check that keeps AI_DEADLINE_SECONDS below it guards the real value. Fallback: 30 s. Capped at 600 s: a
// larger setTimeout overflows 2^31-1 ms and fires at once.
const DEFAULT_TIMEOUT_MS = 30_000;
const MAX_TIMEOUT_MS = 600_000;
export function timeoutMs(raw: unknown): number {
  const seconds = typeof raw === "number" ? raw : Number.NaN;
  return Number.isFinite(seconds) && seconds >= 1 ? Math.min(seconds * 1000, MAX_TIMEOUT_MS) : DEFAULT_TIMEOUT_MS;
}
let requestTimeoutMs = DEFAULT_TIMEOUT_MS;
// "mock" only when the server says so; anything else (including a failed /api/config) fails closed.
let billingProvider = "";
// Prices off (T-185): billing pages, links and price text show only when the server says billing is enabled.
let billingEnabled = false;
export const isBillingEnabled = (): boolean => billingEnabled;
export function setBillingEnabledForTest(value: boolean): void { billingEnabled = value; }
export const isMockBilling = (): boolean => billingProvider === "mock";
export function setBillingProviderForTest(value: string): void { billingProvider = value; }
export async function loadClientConfig(): Promise<void> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5_000);
  billingEnabled = false;
  billingProvider = ""; // only a successful config with "mock" turns it on
  try {
    const response = await fetch("/api/config", { credentials: "same-origin", signal: controller.signal });
    if (response.ok) {
      const config = await response.json();
      requestTimeoutMs = timeoutMs(config.api_timeout_seconds);
      billingEnabled = config.billing_enabled === true;
      billingProvider = typeof config.billing_provider === "string" ? config.billing_provider : "";
    }
  } catch {
    requestTimeoutMs = DEFAULT_TIMEOUT_MS; // no config: keep the safe default
  } finally {
    clearTimeout(timer);
  }
}
// Requests where a 401 is an expected answer, not "your session ended".
const AUTH_PATHS = ["/api/auth/me", "/api/auth/login", "/api/auth/signup", "/api/invitations/accept",
  "/api/auth/password-reset/request", "/api/auth/password-reset/confirm"];
export const SESSION_ENDED = "session-ended";

/** Shared by every request helper: a 401 not_signed_in outside the sign-in calls means the session ended
 * (expired or member removed), so the app goes back to sign-in. */
function endSessionIfSignedOut(status: number, error: unknown, path: string): void {
  if (status === 401 && error === "not_signed_in" && !AUTH_PATHS.includes(path)) {
    window.dispatchEvent(new Event(SESSION_ENDED));
  }
}

export async function api<T>(path: string, options: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), requestTimeoutMs);
  let response: Response;
  try {
    response = await fetch(path, {
      method: options.method ?? "GET",
      credentials: "same-origin",
      // a FormData body sets its own multipart Content-Type (with the boundary)
      headers: options.form ? { "X-Requested-With": "fetch" } : { "Content-Type": "application/json", "X-Requested-With": "fetch" },
      body: options.form ?? (options.body === undefined ? undefined : JSON.stringify(options.body)),
      signal: controller.signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(0, "timeout", "The server took too long to answer. Please try again.");
    }
    throw new ApiError(0, "network", "Can't reach the server. Check your connection and try again.");
  } finally {
    clearTimeout(timer);
  }
  if (response.status === 204) return undefined as T;
  const data = asObject(await response.json().catch(() => ({})));
  // Only a real "not signed in" ends the session: a wrong password on a confirm form is also a 401.
  endSessionIfSignedOut(response.status, data.error, path);
  if (!response.ok) {
    throw new ApiError(response.status, data.error ?? "error", data.message ?? "Something went wrong.", data.fields ?? []);
  }
  return data as T;
}

/** The JSON data export. The body is read as text and must parse: a response that ended early (the server aborts a
 * stream that hits its wall-time cap) is an error, never a file saved as `{}`. */
export async function apiJsonDownload<T = unknown>(path: string): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), Math.max(requestTimeoutMs, 600_000));
  try {
    const response = await fetch(path, { credentials: "same-origin", headers: { "X-Requested-With": "fetch" }, signal: controller.signal });
    const text = await response.text();
    if (!response.ok) {
      let data: { error?: string; message?: string } = {};
      try { data = asObject(JSON.parse(text)); } catch { /* not JSON: keep the generic message */ }
      endSessionIfSignedOut(response.status, data.error, path);
      throw new ApiError(response.status, data.error ?? "error", data.message ?? "Something went wrong.");
    }
    try {
      return JSON.parse(text) as T;
    } catch {
      throw new ApiError(0, "export_incomplete", "The export did not finish, so nothing was saved. Please try again.");
    }
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") throw new ApiError(0, "timeout", "The server took too long to answer. Please try again.");
    throw new ApiError(0, "network", "The export did not finish, so nothing was saved. Check your connection and try again.");
  } finally {
    clearTimeout(timer);
  }
}

/** A file download (the Word export): same-origin cookies, a timeout, and the server's JSON error on a refusal. */
export async function apiDownload(path: string): Promise<{ blob: Blob; filename: string }> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), requestTimeoutMs);
  try {
    const response = await fetch(path, { credentials: "same-origin", headers: { "X-Requested-With": "fetch" }, signal: controller.signal });
    if (!response.ok) {
      const data = asObject(await response.json().catch(() => ({})));
      endSessionIfSignedOut(response.status, data.error, path);
      throw new ApiError(response.status, data.error ?? "error", data.message ?? "Something went wrong.");
    }
    const match = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "");
    return { blob: await response.blob(), filename: match ? match[1] : "tender-draft.docx" };
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") throw new ApiError(0, "timeout", "The server took too long to answer. Please try again.");
    throw new ApiError(0, "network", "Can't reach the server. Check your connection and try again.");
  } finally {
    clearTimeout(timer);
  }
}

export const formatPrice = (pence: number, currency: string) =>
  new Intl.NumberFormat("en-GB", { style: "currency", currency: currency.toUpperCase() }).format(pence / 100);
