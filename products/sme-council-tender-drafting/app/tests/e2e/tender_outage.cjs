// E2E (T-398d): TESTPLAN F3 (database down while a draft task runs) and F4 (database down, the user reloads).
// The API talks to Postgres through tests/e2e/db_proxy.py; creating the file named by E2E_DB_DOWN_FLAG makes the proxy drop every
// connection and refuse new ones, removing it brings the database back. The real cluster is never stopped. ScriptedFakeAI;
// E2E_AI_HOLD_FLAG (e2e_app.py) keeps the draft task in "running" until the scenario lets the model answer.
// Waits are polls with a deadline. The only fixed wait is the simulated 15 s outage of F3.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const h = require("./helpers.cjs");

const DOWN = process.env.E2E_DB_DOWN_FLAG;
const HOLD = process.env.E2E_AI_HOLD_FLAG;
if (!DOWN || !HOLD) throw new Error("E2E_DB_DOWN_FLAG / E2E_AI_HOLD_FLAG are not set: run this through scripts/e2e.sh");
const OUTAGE_MS = 15_000;
const down = () => fs.writeFileSync(DOWN, "down\n");
const up = () => fs.rmSync(DOWN, { force: true });
const hold = () => fs.writeFileSync(HOLD, "hold\n");
const release = () => fs.rmSync(HOLD, { force: true });
const RAW = /Traceback|OperationalError|psycopg|\(internal\)|\[object|undefined|\bNaN\b/;

// Poll `fn` until it returns a truthy value or `ms` pass.
async function until(page, what, ms, fn) {
  const end = Date.now() + ms;
  for (;;) {
    const v = await fn();
    if (v) return v;
    if (Date.now() > end) throw new Error(`timed out waiting for ${what}`);
    await page.waitForTimeout(250);
  }
}

// The API process answers a request (with any status): it did not crash. Uses Node's fetch, not the browser, so the SPA is not involved.
async function apiAnswers(path_) {
  const r = await fetch(`${h.BASE}${path_}`, { signal: AbortSignal.timeout(10_000) });
  return r.status;
}

// F3: a draft task is running, the database goes away for 15 s, then comes back.
const underTask = () => h.runScenario("tender database down under a running task (F3)", async ({ page, step }) => {
  try {
    await h.signUp(page, "Outage Task Ltd");
    const fx = h.FIX;
    const packId = await h.createConfirmedPack(page, "Outage pack", path.join(fx, "tender.docx"), 2);
    await page.goto(`${h.BASE}/evidence`);
    await page.getByRole("heading", { name: "Evidence library" }).waitFor();
    for (const name of ["evidence1.txt", "evidence2.txt"]) await h.uploadEvidence(page, path.join(fx, name));
    await page.goto(`${h.BASE}/pack?id=${packId}`);

    step("F3: queue Draft with the model held, wait until the task is running");
    hold();
    await h.queueTask(page, "Draft the answers", "/draft");
    await until(page, "the draft task to be running", 30_000, async () => {
      const s = await h.call(page, "GET", `/api/packs/${packId}/status`);
      return s.json.tasks.some((t) => t.status === "running");
    });

    step("F3: the database goes away, the model answers into the outage, 15 s pass");
    down();
    // The proxy cuts connections within 0.1 s: let the model answer only once the outage is real, or the draft could commit first.
    await until(page, "the API to notice the outage", 15_000, async () => (await apiAnswers("/healthz")) === 503);
    release();
    await page.waitForTimeout(OUTAGE_MS);
    assert.equal(await apiAnswers("/healthz"), 503, "health should report the database as down");
    assert.equal((await h.call(page, "GET", "/api/auth/me")).status, 503, "/api/auth/me should say unavailable, not 401");

    step("F3: the database comes back: the API serves again and the task ends clearly (done, or failed with a message)");
    up();
    await until(page, "the API to serve again", 30_000, async () => (await apiAnswers("/healthz")) === 200);
    const status = await until(page, "the task to settle", 100_000, async () => {
      const s = await h.call(page, "GET", `/api/packs/${packId}/status`);
      return s.status === 200 && !s.json.tasks.some((t) => t.status === "queued" || t.status === "running") ? s.json : null;
    });
    const draft = status.tasks.find((t) => t.kind === "draft");
    assert.ok(draft, `no draft task in ${JSON.stringify(status.tasks)}`);
    assert.ok(["done", "failed"].includes(draft.status), `draft task ended as ${JSON.stringify(draft)}`);
    step(`F3: the draft task ended as ${draft.status}${draft.error_code ? ` (${draft.error_code})` : ""}`);
    if (draft.status === "failed") {
      await page.goto(`${h.BASE}/pack?id=${packId}`);
      const alert = page.getByRole("alert").filter({ hasText: /did not finish/ });
      await alert.waitFor();
      assert.doesNotMatch(await alert.innerText(), RAW);
    }
    assert.equal((await h.call(page, "GET", "/api/packs")).status, 200, "packs list should work after the outage");
    assert.equal((await h.call(page, "GET", "/api/auth/me")).status, 200, "the session should still be valid after the outage");

    step("F3: the worker is alive: a new draft task runs to done after the outage");
    await page.goto(`${h.BASE}/pack?id=${packId}`);
    const reqs = (await h.call(page, "GET", `/api/packs/${packId}/requirements`)).json.requirements;
    if (draft.status === "done") {  // the commit landed before the cut: every question must really have a draft, and Draft has nothing left to do
      for (const r of reqs) assert.ok((await h.call(page, "GET", `/api/requirements/${r.id}/draft`)).json.draft, `task is done but question ${r.id} has no draft`);
      const refused = await h.call(page, "POST", `/api/packs/${packId}/draft`);
      assert.equal(refused.status, 409, JSON.stringify(refused.json));
      const redo = await h.call(page, "POST", `/api/requirements/${reqs[0].id}/redraft`);
      assert.equal(redo.status, 202, JSON.stringify(redo.json));
    } else {
      await h.queueTask(page, "Draft the answers", "/draft");
    }
    const again = await h.waitIdle(page, packId);
    const latest = again.tasks.find((t) => t.id !== draft.id);
    assert.ok(latest, `no new task in ${JSON.stringify(again.tasks)}`);
    assert.equal(latest.status, "done", `the new task ended as ${JSON.stringify(latest)}`);
  } finally {
    up();
    release();
  }
});

// F4: the database is down and the user reloads or clicks: an outage page that says try again, never the Sign in form (B-4).
const reload = () => h.runScenario("tender database down on reload (F4)", async ({ page, step }) => {
  try {
    await h.signUp(page, "Outage Reload Ltd");
    await page.goto(`${h.BASE}/packs`);
    await page.getByRole("heading", { name: "Tender packs" }).waitFor();
    const url = page.url();

    step("F4: database down, reload: the outage page appears, not the Sign in form");
    down();
    await until(page, "the API to notice the outage", 15_000, async () => (await apiAnswers("/healthz")) === 503);  // the proxy cuts connections within 0.1 s
    await page.reload();
    const alert = page.getByRole("alert").filter({ hasText: "We can't reach the service right now" });
    await alert.waitFor();
    const text = await alert.innerText();
    assert.match(text, /Try again/);
    assert.doesNotMatch(text, RAW);
    assert.equal(await page.getByRole("heading", { name: /sign in/i }).count(), 0, "the Sign in form is shown during an outage");
    assert.equal(await page.getByLabel("Password").count(), 0, "a password field is shown during an outage");
    assert.equal(page.url(), url, "the URL changed (redirected to /login)");

    step("F4: Try again while still down keeps the outage page");
    await Promise.all([
      page.waitForResponse((r) => r.url().endsWith("/api/auth/me") && r.status() === 503),
      page.getByRole("button", { name: "Try again" }).click(),
    ]);
    await alert.waitFor();
    await page.getByRole("button", { name: "Try again" }).waitFor();
    assert.equal(await page.getByLabel("Password").count(), 0);

    step("F4: database back, Try again returns to the packs page, still signed in");
    up();
    await until(page, "the API to serve again", 30_000, async () => (await apiAnswers("/healthz")) === 200);
    await page.getByRole("button", { name: "Try again" }).click();
    await page.getByRole("heading", { name: "Tender packs" }).waitFor();
    assert.equal(page.url(), url);
  } finally {
    up();
  }
});

(async () => { await underTask(); await reload(); })();
