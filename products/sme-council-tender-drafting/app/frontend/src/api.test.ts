import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { reply, stubFetch } from "./test-utils";
import { api, ApiError, apiDownload, apiErrorMessage, fieldLabel, apiJsonDownload, formatPrice, isBillingEnabled, isMockBilling, loadClientConfig, SESSION_ENDED, setBillingProviderForTest, timeoutMs } from "./api";

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  fetchMock = stubFetch();
});
afterEach(() => {
  vi.useRealTimers();
});

describe("api: request shape", () => {
  it("sends same-origin cookies and the CSRF header on a GET", async () => {
    fetchMock.mockResolvedValue(reply(200, { ok: 1 }));
    await expect(api("/api/things")).resolves.toEqual({ ok: 1 });
    const [path, init] = fetchMock.mock.calls[0];
    expect(path).toBe("/api/things");
    expect(init.method).toBe("GET");
    expect(init.credentials).toBe("same-origin");
    expect(init.headers["X-Requested-With"]).toBe("fetch");
    expect(init.headers["Content-Type"]).toBe("application/json");
    expect(init.body).toBeUndefined();
  });

  it("JSON-encodes the body and keeps the CSRF header on writes", async () => {
    fetchMock.mockResolvedValue(reply(200, {}));
    await api("/api/items", { method: "POST", body: { title: "a" } });
    const init = fetchMock.mock.calls[0][1];
    expect(init.method).toBe("POST");
    expect(init.body).toBe('{"title":"a"}');
    expect(init.headers["X-Requested-With"]).toBe("fetch");
  });

  it("returns undefined for 204 without parsing a body", async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
    await expect(api("/api/items/1", { method: "DELETE" })).resolves.toBeUndefined();
  });
});

describe("api: errors", () => {
  it("turns an error response into an ApiError with code, message and fields", async () => {
    fetchMock.mockResolvedValue(reply(422, { error: "validation", message: "Check the form.", fields: [{ field: "password", problem: "Too short." }] }));
    const err = await api("/api/auth/signup", { method: "POST", body: {} }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 422, code: "validation", message: "Check the form.", fields: [{ field: "password", problem: "Too short." }] });
  });

  it("falls back to generic text when the error body is not JSON", async () => {
    fetchMock.mockResolvedValue(new Response("<html>502</html>", { status: 502 }));
    const err = await api("/api/x").catch((e) => e);
    expect(err).toMatchObject({ status: 502, code: "error", message: "Something went wrong.", fields: [] });
  });

  it("reports a network failure in plain English", async () => {
    fetchMock.mockRejectedValue(new TypeError("Failed to fetch"));
    const err = await api("/api/x").catch((e) => e);
    expect(err).toMatchObject({ status: 0, code: "network" });
    expect((err as Error).message).toMatch(/can't reach the server/i);
  });

  it("validates the served timeout, falls back to 30 seconds and caps it at 600", () => {
    expect(timeoutMs(undefined)).toBe(30_000);
    expect(timeoutMs("60")).toBe(30_000);
    expect(timeoutMs(0)).toBe(30_000);
    expect(timeoutMs(Number.NaN)).toBe(30_000);
    expect(timeoutMs(60)).toBe(60_000);
    expect(timeoutMs(3_000_000)).toBe(600_000);
    expect(timeoutMs(Number.POSITIVE_INFINITY)).toBe(30_000);
  });

  it("uses the timeout served at /api/config, and the default if that call fails", async () => {
    vi.useFakeTimers();
    fetchMock.mockResolvedValueOnce(reply(200, { api_timeout_seconds: 60 }));
    await loadClientConfig();
    expect(fetchMock.mock.calls[0][0]).toBe("/api/config");
    fetchMock.mockImplementation((_p: string, init: RequestInit) => new Promise((_res, rej) => {
      init.signal!.addEventListener("abort", () => rej(new DOMException("aborted", "AbortError")));
    }));
    let outcome: unknown = "pending";
    const pending = api("/api/slow").catch((e) => (outcome = e));
    await vi.advanceTimersByTimeAsync(30_000);
    expect(outcome).toBe("pending"); // still waiting at 30 s: the served 60 s is in force
    await vi.advanceTimersByTimeAsync(30_000);
    await pending;
    expect(outcome).toMatchObject({ code: "timeout" });
    fetchMock.mockRejectedValueOnce(new TypeError("down"));
    await loadClientConfig();
    const again = api("/api/slow").catch((e) => (outcome = e));
    await vi.advanceTimersByTimeAsync(30_000);
    await again;
    expect(outcome).toMatchObject({ code: "timeout" });
  });

  it("gives up on a hung /api/config after 5 seconds and keeps the 30 second default", async () => {
    vi.useFakeTimers();
    fetchMock.mockImplementation((_p: string, init: RequestInit) => new Promise((_res, rej) => {
      init.signal!.addEventListener("abort", () => rej(new DOMException("aborted", "AbortError")));
    }));
    let settled = false;
    const loading = loadClientConfig().then(() => { settled = true; });
    await vi.advanceTimersByTimeAsync(4_900);
    expect(settled).toBe(false);
    await vi.advanceTimersByTimeAsync(200);
    expect(settled).toBe(true);
    await loading;
    let outcome: unknown = "pending";
    const pending = api("/api/slow").catch((e) => (outcome = e));
    await vi.advanceTimersByTimeAsync(30_000);
    await pending;
    expect(outcome).toMatchObject({ code: "timeout" });
  });

  it("aborts after 30 seconds (the default) and reports a timeout", async () => {
    vi.useFakeTimers();
    fetchMock.mockImplementation((_path: string, init: RequestInit) => new Promise((_resolve, reject) => {
      init.signal!.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
    }));
    const pending = api("/api/slow").catch((e) => e);
    await vi.advanceTimersByTimeAsync(30_000);
    const err = await pending;
    expect(err).toMatchObject({ status: 0, code: "timeout" });
  });
});

describe("api: session end", () => {
  let ended: ReturnType<typeof vi.fn<() => void>>;
  beforeEach(() => {
    ended = vi.fn<() => void>();
    window.addEventListener(SESSION_ENDED, ended);
  });
  afterEach(() => window.removeEventListener(SESSION_ENDED, ended));

  it("signals when a normal request gets not_signed_in", async () => {
    fetchMock.mockResolvedValue(reply(401, { error: "not_signed_in", message: "Sign in." }));
    await expect(api("/api/items")).rejects.toBeInstanceOf(ApiError);
    expect(ended).toHaveBeenCalledTimes(1);
  });

  it.each(["/api/auth/me", "/api/auth/login", "/api/auth/signup", "/api/invitations/accept",
    "/api/auth/password-reset/request", "/api/auth/password-reset/confirm"])("does not signal on a 401 from %s", async (path) => {
    fetchMock.mockResolvedValue(reply(401, { error: "not_signed_in" }));
    await expect(api(path)).rejects.toBeInstanceOf(ApiError);
    expect(ended).not.toHaveBeenCalled();
  });

  it("does not signal on a 401 that is not not_signed_in (e.g. wrong current password)", async () => {
    fetchMock.mockResolvedValue(reply(401, { error: "invalid_credentials", message: "Wrong password." }));
    await expect(api("/api/account/delete", { method: "POST" })).rejects.toMatchObject({ code: "invalid_credentials" });
    expect(ended).not.toHaveBeenCalled();
  });
});

describe("formatPrice", () => {
  it("formats pence as pounds in en-GB", () => {
    expect(formatPrice(4900, "gbp")).toBe("£49.00");
    expect(formatPrice(5, "GBP")).toBe("£0.05");
  });
});

describe("loadClientConfig: billing_provider", () => {
  beforeEach(() => setBillingProviderForTest(""));
  afterEach(() => setBillingProviderForTest(""));

  it("is off before any config is loaded (fails closed)", async () => {
    vi.resetModules();
    const fresh = await import("./api");
    expect(fresh.isMockBilling()).toBe(false);
  });

  it.each([[500], [404]])("is off when /api/config answers %i, even with billing_provider mock in the body", async (status) => {
    setBillingProviderForTest("mock");
    fetchMock.mockResolvedValueOnce(reply(status, { billing_provider: "mock" }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
  });

  it("billing_enabled is true only when the server says so (prices off by default)", async () => {
    fetchMock.mockResolvedValueOnce(reply(200, { billing_provider: "mock" }));
    await loadClientConfig();
    expect(isBillingEnabled()).toBe(false);
    fetchMock.mockResolvedValueOnce(reply(200, { billing_provider: "mock", billing_enabled: true }));
    await loadClientConfig();
    expect(isBillingEnabled()).toBe(true);
    fetchMock.mockResolvedValueOnce(reply(500, {}));
    await loadClientConfig();
    expect(isBillingEnabled()).toBe(false);
  });

  it("turns mock billing on only when the server says \"mock\"", async () => {
    fetchMock.mockResolvedValueOnce(reply(200, { api_timeout_seconds: 30, billing_provider: "mock" }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(true);
  });

  it("leaves mock billing off for a real provider or a missing field", async () => {
    fetchMock.mockResolvedValueOnce(reply(200, { billing_provider: "stripe" }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
    setBillingProviderForTest("mock");
    fetchMock.mockResolvedValueOnce(reply(200, { api_timeout_seconds: 30 }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
  });

  it.each([["Mock"], ["MOCK"], [" mock"], ["mock "], ["mockery"], ["not-mock"], [""]])("treats a near-miss string billing_provider (%j) as not mock (exact match only)", async (value) => {
    setBillingProviderForTest("mock");
    fetchMock.mockResolvedValueOnce(reply(200, { billing_provider: value }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
  });

  it.each([[true], [1], [["mock"]], [{ name: "mock" }], [null]])("treats a non-string billing_provider (%j) as not mock", async (value) => {
    setBillingProviderForTest("mock");
    fetchMock.mockResolvedValueOnce(reply(200, { billing_provider: value }));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
  });

  it("is off when /api/config cannot be reached", async () => {
    setBillingProviderForTest("mock");
    fetchMock.mockRejectedValueOnce(new TypeError("down"));
    await loadClientConfig();
    expect(isMockBilling()).toBe(false);
  });
});

describe("T-405 S-3/S-4: field names on validation errors", () => {
  const err = (fields: { field: string; problem: string }[]) => new ApiError(422, "invalid_input", "Some fields need fixing.", fields);
  it("puts the field label in front of raw validator text", () => {
    expect(apiErrorMessage(err([{ field: "q", problem: "Field required" }]))).toBe("Search: Field required");
    expect(apiErrorMessage(err([{ field: "title", problem: "Field required" }]))).toBe("Pack title: Field required");
  });
  it("humanizes unknown fields, dropping list positions", () => {
    expect(apiErrorMessage(err([{ field: "items.0.text", problem: "Input should be a valid string" }]))).toBe("Item text: Input should be a valid string");
    expect(apiErrorMessage(err([{ field: "word_limit", problem: "Input should be a valid integer" }]))).toBe("Word limit: Input should be a valid integer");
  });
  it("leaves the server's own sentences alone", () => {
    expect(apiErrorMessage(err([{ field: "q", problem: "Search is too long (at most 2000 characters)." }]))).toBe("Search is too long (at most 2000 characters).");
    expect(apiErrorMessage(err([{ field: "", problem: "The request body is not valid JSON." }]))).toBe("The request body is not valid JSON.");
  });
  it("T-424: a min-length validator error reads as plain English", () => {
    expect(apiErrorMessage(err([{ field: "title", problem: "String should have at least 1 character" }]))).toBe("Pack title can't be empty.");
    expect(apiErrorMessage(err([{ field: "buyer", problem: "String should have at least 1 character" }]))).toBe("Buyer can't be empty.");
    // The server's own sentences (errors.py maps string_too_short and too_short) pass through unchanged.
    expect(apiErrorMessage(err([{ field: "items", problem: "Items can't be empty." }]))).toBe("Items can't be empty.");
    expect(apiErrorMessage(err([{ field: "items", problem: "Items is too short (at least 2 items)." }]))).toBe("Items is too short (at least 2 items).");
    expect(apiErrorMessage(err([{ field: "password", problem: "String should have at least 12 characters" }]))).toBe("Password is too short (at least 12 characters).");
    expect(apiErrorMessage(err([{ field: "", problem: "String should have at least 1 character" }]))).toBe("This field can't be empty.");
    expect(apiErrorMessage(err([{ field: "title", problem: "String should have at least 1 character" }]))).not.toMatch(/String should/);
  });
  it("falls back to the generic message when no label can be built", () => {
    expect(apiErrorMessage(err([{ field: "", problem: "Field required" }]))).toBe("Some fields need fixing.");
    expect(apiErrorMessage(err([{ field: "0", problem: "Field required" }]))).toBe("Some fields need fixing.");
  });
});

describe("apiJsonDownload (T-413: a truncated export is an error, not a saved file)", () => {
  const raw = (status: number, body: string) => new Response(body, { status, headers: { "Content-Type": "application/json" } });

  it("returns a complete export", async () => {
    fetchMock.mockResolvedValue(raw(200, '{"tenant":{"id":"t"},"ai_tokens_this_month":0}'));
    await expect(apiJsonDownload("/api/account/export")).resolves.toEqual({ tenant: { id: "t" }, ai_tokens_this_month: 0 });
  });

  it("refuses a 200 body that does not parse (cut off at the server's wall-time cap)", async () => {
    fetchMock.mockResolvedValue(raw(200, '{"tenant":{"id":"t"},"documents":[{"a":1},{"a"'));
    const err = (await apiJsonDownload("/api/account/export").catch((e) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("export_incomplete");
    expect(err.message).toMatch(/did not finish/);
  });

  it("refuses an empty 200 body instead of returning {}", async () => {
    fetchMock.mockResolvedValue(raw(200, ""));
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ code: "export_incomplete" });
  });

  it("maps an aborted body read (connection closed mid-stream) to a network error", async () => {
    const res = raw(200, "{}");
    vi.spyOn(res, "text").mockRejectedValue(new TypeError("network error"));
    fetchMock.mockResolvedValue(res);
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ code: "network" });
  });

  it("keeps the server's error for a refusal", async () => {
    fetchMock.mockResolvedValue(raw(429, '{"error":"export_in_progress","message":"An export is already running."}'));
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ status: 429, code: "export_in_progress" });
  });
});

describe("download helpers: session end (T-415)", () => {
  let ended: ReturnType<typeof vi.fn<() => void>>;
  beforeEach(() => {
    ended = vi.fn<() => void>();
    window.addEventListener(SESSION_ENDED, ended);
  });
  afterEach(() => window.removeEventListener(SESSION_ENDED, ended));
  const raw = (status: number, body: string) => new Response(body, { status, headers: { "Content-Type": "application/json" } });

  it("apiJsonDownload sends an expired session back to sign-in", async () => {
    fetchMock.mockResolvedValue(raw(401, '{"error":"not_signed_in","message":"Sign in."}'));
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ status: 401, code: "not_signed_in" });
    expect(ended).toHaveBeenCalledTimes(1);
  });

  it("apiDownload sends an expired session back to sign-in", async () => {
    fetchMock.mockResolvedValue(raw(401, '{"error":"not_signed_in","message":"Sign in."}'));
    await expect(apiDownload("/api/packs/p1/export")).rejects.toMatchObject({ status: 401, code: "not_signed_in" });
    expect(ended).toHaveBeenCalledTimes(1);
  });

  it("does not end the session for other refusals", async () => {
    fetchMock.mockResolvedValue(raw(401, '{"error":"wrong_password","message":"Wrong password."}'));
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ status: 401 });
    fetchMock.mockResolvedValue(raw(403, '{"error":"forbidden","message":"Owners only."}'));
    await expect(apiDownload("/api/packs/p1/export")).rejects.toMatchObject({ status: 403 });
    fetchMock.mockResolvedValue(raw(401, "not json"));
    await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ status: 401, code: "error" });
    fetchMock.mockResolvedValue(raw(401, "not json"));
    await expect(apiDownload("/api/packs/p1/export")).rejects.toMatchObject({ status: 401, code: "error" });
    expect(ended).not.toHaveBeenCalled();
  });

  it("a JSON null error body is a plain refusal, not a network error (T-416)", async () => {
    for (const body of ["null", "42", '"oops"']) {
      fetchMock.mockResolvedValue(raw(500, body));
      await expect(apiJsonDownload("/api/account/export")).rejects.toMatchObject({ status: 500, code: "error", message: "Something went wrong." });
      fetchMock.mockResolvedValue(raw(500, body));
      await expect(apiDownload("/api/packs/p1/export")).rejects.toMatchObject({ status: 500, code: "error", message: "Something went wrong." });
      fetchMock.mockResolvedValue(raw(500, body));
      await expect(api("/api/x")).rejects.toMatchObject({ status: 500, code: "error" });
    }
    expect(ended).not.toHaveBeenCalled();
  });
});

describe("fieldLabel (T-414)", () => {
  it("uses own labels only, never Object.prototype names", () => {
    expect(fieldLabel("company_name")).toBe("Company name");
    expect(fieldLabel("constructor")).toBe("Constructor");
    expect(fieldLabel("toString")).toBe("ToString");
  });
});
