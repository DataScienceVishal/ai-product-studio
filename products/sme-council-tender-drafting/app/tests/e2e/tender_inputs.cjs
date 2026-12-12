// E2E (T-398c): TESTPLAN F5 (bad input gets a plain field-level message), U5 (session revoked in another tab) and F1 (the AI
// call times out in the worker). ScriptedFakeAI; F1 uses the e2e_app.py hook (a flag file makes every AI call raise TimeoutError).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const h = require("./helpers.cjs");

// Scratch files for the upload steps live in a private temp dir, removed when the scenario ends (not fixed names in os.tmpdir()).
const scratch = () => fs.mkdtempSync(path.join(process.env.E2E_FIXTURES || os.tmpdir(), "tender-inputs-"));

const FLAG = process.env.E2E_AI_FAIL_FLAG;  // set by scripts/e2e.sh to a file in its private log dir
if (!FLAG) throw new Error("E2E_AI_FAIL_FLAG is not set: run this through scripts/e2e.sh");
// No raw validator text, codes or stack-like words may reach the reader.
const RAW = /Field required|String should|\bvalue_error\b|invalid_input|\(internal\)|Traceback|\[object|undefined|\bNaN\b/;

async function alertText(page) {
  const a = page.getByRole("alert").first();
  await a.waitFor();
  return (await a.innerText()).trim();
}

// F5: bad input on the pack form, the sign-up form and the evidence upload.
const badInput = () => h.runScenario("tender bad input (F5)", async ({ page, step }) => {
  const tmp = scratch();
  try {
    step("F5: the company-name field stops at 120 characters in the browser; the server names the field and limit if it is bypassed (B-9)");
    await page.goto(`${h.BASE}/signup`);
    await page.getByLabel("Company name").fill("C".repeat(130));
    assert.equal((await page.getByLabel("Company name").inputValue()).length, 120, "the company-name field accepts more than 120 characters");
    const direct = await h.call(page, "POST", "/api/auth/signup", { company_name: "C".repeat(130), email: `tender+f5${Date.now()}@e2e.test`, password: "a long enough passphrase" });
    assert.equal(direct.status, 422, JSON.stringify(direct.json));
    let msg = direct.json.fields.map((f) => `${f.field}: ${f.problem}`).join("; ");
    assert.match(msg, /company_name: Company name is too long \(at most 120 characters\)\./, `message: ${msg}`);
    assert.equal((msg.match(/at most 120/g) || []).length, 1, `message repeated: ${msg}`);

    step("F5: a 110-character unbroken company name signs up; the page does not scroll sideways at 375px (B-8)");
    await page.setViewportSize({ width: 375, height: 800 });
    const long = "U".repeat(110);
    await h.signUp(page, long);
    const created = await h.call(page, "POST", "/api/packs", { title: "L".repeat(110) + "x", buyer: "B".repeat(110) });
    assert.equal(created.status, 201);
    await page.goto(`${h.BASE}/packs`);
    await page.getByRole("heading", { name: "Tender packs" }).waitFor();
    await page.getByRole("link").filter({ hasText: "LLLLLLLLLL" }).first().waitFor();
    const widths = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
    assert.ok(widths.sw <= widths.iw, `packs page is ${widths.sw}px wide at ${widths.iw}px`);
    await page.setViewportSize({ width: 1280, height: 800 });

    step("F5: empty and whitespace pack titles are refused without making a pack (field-level message)");
    await page.goto(`${h.BASE}/packs`);
    await page.getByRole("heading", { name: "Tender packs" }).waitFor();
    const before = (await h.call(page, "GET", "/api/packs")).json.packs.length;
    await page.getByRole("button", { name: "Create pack" }).click(); // empty: the browser's required check or the server must stop it
    await page.getByLabel("Pack title").fill("   ");
    await page.getByRole("button", { name: "Create pack" }).click();
    msg = await alertText(page);
    assert.match(msg, /title/i, `whitespace title: no field named: ${msg}`);
    assert.doesNotMatch(msg, RAW, `GAP-F5a: raw validator text shown for a whitespace pack title: ${msg}`);
    assert.match(msg, /Pack title can't be empty\./, `whitespace title: not a plain message: ${msg}`);
    assert.equal((await h.call(page, "GET", "/api/packs")).json.packs.length, before, "a pack was created from a blank title");

    step("F5: a 5000-character title: the field stops at 200 in the browser; the server names the field and limit if bypassed (B-6)");
    await page.getByLabel("Pack title").fill("T".repeat(5000));
    assert.equal((await page.getByLabel("Pack title").inputValue()).length, 200, "the title field accepts more than 200 characters");
    const big = await h.call(page, "POST", "/api/packs", { title: "T".repeat(5000) });
    assert.equal(big.status, 422);
    msg = big.json.fields.map((f) => `${f.field}: ${f.problem}`).join("; ");
    assert.match(msg, /title/i, `no field named: ${msg}`);
    assert.match(msg, /200/, `no limit named: ${msg}`);
    assert.doesNotMatch(msg, RAW, `raw text shown: ${msg}`);
    assert.equal((await h.call(page, "GET", "/api/packs")).json.packs.length, before, "a pack was created from a 5000-character title");

    step("F5: wrong file type on Evidence is refused in plain words, nothing is stored");
    await page.goto(`${h.BASE}/evidence`);
    await page.getByRole("heading", { name: "Evidence library" }).waitFor();
    const png = path.join(tmp, "not-evidence.png");
    fs.writeFileSync(png, Buffer.from("89504e470d0a1a0a0000000d49484452", "hex"));
    await page.getByLabel("File (PDF, Word or text)").setInputFiles(png);
    await page.getByRole("button", { name: "Upload" }).click();
    msg = await alertText(page);
    assert.match(msg, /PDF|Word|text/i, `the message does not say what is accepted: ${msg}`);
    assert.doesNotMatch(msg, RAW, `raw text shown: ${msg}`);
    assert.equal((await h.call(page, "GET", "/api/evidence/documents")).json.documents.length, 0, "a wrong-type file was stored");

    step("F5: an empty .txt on Evidence is refused in plain words");
    const empty = path.join(tmp, "empty-evidence.txt");
    fs.writeFileSync(empty, "");
    await page.getByLabel("File (PDF, Word or text)").setInputFiles(empty);
    await page.getByRole("button", { name: "Upload" }).click();
    msg = await alertText(page);
    assert.doesNotMatch(msg, RAW, `raw text shown: ${msg}`);
    assert.ok(msg.length > 10, `message too short: ${msg}`);
    assert.equal((await h.call(page, "GET", "/api/evidence/documents")).json.documents.length, 0, "an empty file was stored");
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

// U5: the session is revoked on the server from a second tab; the first tab holds a half-filled form.
const revoked = () => h.runScenario("tender session revoked in another tab (U5)", async ({ page, context, step }) => {
  const { chromium } = require("playwright");
  await h.signUp(page, "Revoked Grounds Ltd");
  await page.goto(`${h.BASE}/packs`);
  await page.getByRole("heading", { name: "Tender packs" }).waitFor();
  await page.getByLabel("Pack title").fill("Half filled pack");
  await page.getByLabel("Buyer (council)").fill("Northfield Council");

  step("U5: sign out in a second browser context that holds a copy of the same session (the server revokes it)");
  const browser2 = await chromium.launch();
  try {
    const ctx2 = await browser2.newContext();
    await ctx2.addCookies(await context.cookies());
    const tab2 = await ctx2.newPage();
    await tab2.goto(`${h.BASE}/packs`);
    await tab2.getByRole("heading", { name: "Tender packs" }).waitFor();
    await tab2.getByRole("button", { name: "Sign out" }).click();
    await tab2.getByRole("heading", { name: "Sign in" }).waitFor();
  } finally {
    await browser2.close();
  }

  step("U5: submit the half-filled form in tab 1: told the session ended, asked to sign in");
  await page.getByRole("button", { name: "Create pack" }).click();
  await page.waitForURL(/\/login\?reason=session-ended/);
  await page.getByText("Your session ended, please sign in again.").waitFor();
  assert.equal(await page.getByRole("heading", { name: "Sign in" }).count(), 1);
  assert.equal((await h.call(page, "GET", "/api/auth/me")).status, 401, "the revoked session still works");
});

// F1: the model call times out in the worker. The task fails with friendly words, the pack is unharmed, and a retry works.
const aiTimeout = () => h.runScenario("tender AI timeout in the worker (F1)", async ({ page, step }) => {
  await h.signUp(page, "Timeout Grounds Ltd");
  try { fs.rmSync(FLAG, { force: true }); } catch { /* none */ }
  try {
    await page.goto(`${h.BASE}/packs`);
    await page.getByLabel("Pack title").fill("Timeout pack");
    await page.getByLabel("Buyer (council)").fill("Northfield Council");
    await page.getByLabel(/Tender document/).setInputFiles(path.join(h.FIX, "tender.docx"));
    await page.getByRole("button", { name: "Create pack" }).click();
    await page.getByRole("heading", { name: "Timeout pack" }).waitFor();
    const packId = new URL(page.url()).searchParams.get("id");

    step("F1: extract with the model timing out: task failed, plain message, no raw code, nothing extracted");
    fs.writeFileSync(FLAG, "1");
    await h.queueTask(page, "Find the requirements", "/extract");
    const banner = page.getByRole("alert").filter({ hasText: /did not finish/ });
    await banner.waitFor({ timeout: h.LONG });
    const text = await banner.innerText();
    assert.match(text, /took too long to answer/i, `a timeout must read as "took too long", not a crash: ${text}`);
    assert.doesNotMatch(text, /something went wrong on our side/i, `a timeout was shown as an internal error: ${text}`);
    assert.match(text, /You can (run it|try) again|Please try again/i, `no way forward offered: ${text}`);
    assert.doesNotMatch(text, RAW, `raw code shown: ${text}`);
    const status = await h.waitIdle(page, packId);
    const failed = status.tasks.filter((t) => t.status === "failed");
    assert.ok(failed.length >= 1, `no failed task: ${JSON.stringify(status.tasks)}`);
    assert.ok(failed.every((t) => t.error_code === "timeout"), `a model timeout must be stored as code "timeout": ${JSON.stringify(failed)}`);
    const reqs = await h.call(page, "GET", `/api/packs/${packId}/requirements`);
    assert.equal(reqs.status, 200);
    assert.equal(reqs.json.requirements.length, 0, "a failed extract left requirements behind");
    const docs = await h.call(page, "GET", `/api/packs/${packId}/documents`);
    assert.equal(docs.json.documents.length, 1, "the tender document was lost");

    step("F1: the model recovers: the same button works, the task completes");
    fs.rmSync(FLAG, { force: true });
    await page.reload();
    await h.queueTask(page, "Find the requirements", "/extract");
    const after = await h.waitIdle(page, packId);
    assert.ok(!after.tasks.some((t) => t.status === "queued" || t.status === "running"));
    const ok = await h.call(page, "GET", `/api/packs/${packId}/requirements`);
    assert.ok(ok.json.requirements.length >= 1, "retry did not extract anything");
    await page.getByRole("alert").filter({ hasText: /did not finish/ }).waitFor({ state: "detached" });
  } finally {
    fs.rmSync(FLAG, { force: true });
  }
});

(async () => { await badInput(); await revoked(); await aiTimeout(); })();
