// E2E (T-398b): browser regression tests for TESTPLAN rows F6 (offline on submit), F7 (slow network), T2 (tenant isolation in the
// browser), U4 (expired session on an action) and U2 (double click on every action button). ScriptedFakeAI, no model calls.
// Waits are on page state, never fixed sleeps; the only timers are the simulated 3 s network delay (F7) and the 1.5 s "no
// second request arrives" window (U2), which can only be checked by letting time pass.
const assert = require("node:assert/strict");
const path = require("node:path");
const h = require("./helpers.cjs");

const OFFLINE = /Can't reach the server\. Check your connection and try again\./;

// Count the requests the page sends to `${method} <pathname>` for each pattern.
function countRequests(page, patterns) {
  const seen = Object.fromEntries(Object.keys(patterns).map((k) => [k, 0]));
  page.on("request", (r) => {
    const p = new URL(r.url()).pathname;
    for (const [k, [method, re]] of Object.entries(patterns)) if (r.method() === method && re.test(p)) seen[k] += 1;
  });
  return seen;
}

// F6: the browser loses the network while a form is submitted.
const offline = () => h.runScenario("tender offline on submit (F6)", async ({ page, context, step }) => {
  await h.signUp(page, "Offline Grounds Ltd");
  const evidence = path.join(h.FIX, "evidence1.txt");

  step("F6: Upload on the Evidence page while offline");
  await page.goto(`${h.BASE}/evidence`);
  await page.getByRole("heading", { name: "Evidence library" }).waitFor();
  await page.getByLabel("File (PDF, Word or text)").setInputFiles(evidence);
  await context.setOffline(true);
  await page.getByRole("button", { name: "Upload" }).click();
  await page.getByRole("alert").filter({ hasText: OFFLINE }).waitFor();
  await page.getByRole("button", { name: "Upload" }).waitFor(); // "Working…" is gone: the button is back
  assert.equal(await page.getByRole("button", { name: "Upload" }).isEnabled(), true, "Upload stays disabled after the failure");

  step("F6: back online, the same click now works (the chosen file was kept)");
  await context.setOffline(false);
  await page.getByRole("button", { name: "Upload" }).click();
  await page.getByText(/Added: \d+ passages? (is|are) now available to cite\./).waitFor();
  await page.getByText("evidence1.txt").first().waitFor();

  step("F6: Create pack while offline, then online");
  await page.goto(`${h.BASE}/packs`);
  await page.getByRole("heading", { name: "Tender packs" }).waitFor();
  await page.getByLabel("Pack title").fill("Offline pack");
  await context.setOffline(true);
  await page.getByRole("button", { name: "Create pack" }).click();
  await page.getByRole("alert").filter({ hasText: OFFLINE }).waitFor();
  assert.equal(await page.getByRole("button", { name: "Create pack" }).isEnabled(), true, "Create pack stays disabled after the failure");
  assert.equal(await page.getByLabel("Pack title").inputValue(), "Offline pack", "the typed title was lost");
  await context.setOffline(false);
  await page.getByRole("button", { name: "Create pack" }).click();
  await page.getByRole("heading", { name: "Offline pack" }).waitFor();
  const packs = (await h.call(page, "GET", "/api/packs")).json.packs.filter((p) => p.title === "Offline pack");
  assert.equal(packs.length, 1, `expected exactly one pack, found ${packs.length}`);
});

// F7: every API call takes 3 s. The page must say it is loading, then show the content, with no error.
const slow = () => h.runScenario("tender slow network (F7)", async ({ page, step }) => {
  await h.signUp(page, "Slow Grounds Ltd");
  const made = await h.call(page, "POST", "/api/packs", { title: "Slow pack", buyer: "Northfield Council" });
  assert.equal(made.status, 201);
  const delayed = [];
  await page.route("**/api/**", async (route) => {
    delayed.push(new URL(route.request().url()).pathname);
    await new Promise((resolve) => setTimeout(resolve, 3000)); // the simulated slow network
    await route.continue().catch(() => {}); // the page may have moved on
  });
  step("F7: open the packs page with 3 s per API call");
  await page.goto(`${h.BASE}/packs`);
  await page.getByText("Loading…").first().waitFor({ state: "visible" });
  assert.equal(await page.getByRole("alert").count(), 0, "an error is shown while loading");
  await page.getByRole("link", { name: "Slow pack" }).waitFor({ timeout: 30_000 });
  assert.equal(await page.getByRole("alert").count(), 0, "an error is shown after a slow load");
  assert.equal(await page.getByText("Loading…").count(), 0, "still loading after the content arrived");
  assert.ok(delayed.some((p) => p === "/api/packs"), `the packs call was not delayed: ${delayed}`);
  step("F7: the pack page loads slowly too, without an error");
  await page.getByRole("link", { name: "Slow pack" }).click();
  await page.getByRole("heading", { name: "Slow pack" }).waitFor({ timeout: 30_000 });
  assert.equal(await page.getByRole("alert").count(), 0, "an error is shown on the slow pack page");
});

// T2: a second firm opens the first firm's pack URL in its own browser context.
const isolation = () => h.runScenario("tender tenant isolation in the browser (T2)", async ({ page, context, step }) => {
  const SECRET_TITLE = "Tenant A secret bid 7741";
  await h.signUp(page, "Tenant A Ltd");
  const packId = await h.createConfirmedPack(page, SECRET_TITLE, path.join(h.FIX, "tender.docx"), 2);
  await page.goto(`${h.BASE}/evidence`);
  await h.uploadEvidence(page, path.join(h.FIX, "evidence1.txt"));

  step("T2: tenant B signs up in a separate context and opens A's pack URLs");
  const other = await context.browser().newContext();
  try {
    const b = await other.newPage();
    b.setDefaultTimeout(30_000);
    await h.signUp(b, "Tenant B Ltd");
    // Every GET /api/packs/{id}/... each page loads on open (no networkidle: it breaks if polling is ever added).
    const loaders = { pack: ["", "/documents", "/requirements", "/status"], checklist: ["/requirements", "/status"], coverage: ["/coverage", "/status"] };
    for (const [route, suffixes] of Object.entries(loaders)) {
      // Register the waits before navigating so no response is missed.
      const loaded = suffixes.map((s) => b.waitForResponse((r) => r.request().method() === "GET" && new URL(r.url()).pathname === `/api/packs/${packId}${s}`));
      await b.goto(`${h.BASE}/${route}?id=${packId}`);
      await b.getByRole("alert").filter({ hasText: "That tender pack doesn't exist." }).waitFor();
      // The alert comes from one request; wait for every other loader (status, requirements, ...) to answer before reading
      // the page, so a late response carrying A's data would still be caught.
      await Promise.all(loaded);
      // (No wait for "Loading…" to vanish: on a missing pack some lists legitimately never leave their placeholder.)
      const text = await b.locator("body").innerText();
      for (const leak of [SECRET_TITLE, "Northfield Council", "tender.docx", "Tenant A"]) {
        assert.ok(!text.includes(leak), `/${route}: tenant A data "${leak}" is on tenant B's page`);
      }
      assert.equal(await b.getByRole("button", { name: /Find the requirements|Draft the answers|Check the claims|Export Word document/ }).count(), 0, `/${route}: action buttons shown for another firm's pack`);
    }
    const list = (await h.call(b, "GET", "/api/packs")).json;
    assert.deepEqual(list.packs, [], "tenant B's pack list is not empty");
  } finally {
    await other.close();
  }
  step("T2: tenant A still sees its own pack");
  await page.goto(`${h.BASE}/pack?id=${packId}`);
  await page.getByRole("heading", { name: SECRET_TITLE }).waitFor();
});

// U4: the session cookie disappears (expired) and the user clicks an action.
const expired = () => h.runScenario("tender expired session on action (U4)", async ({ page, context, step }) => {
  // One sign-up only: the server limits sign-ups per minute, so the second expiry reuses these credentials to sign in again.
  const email = `expired+${Date.now()}@e2e.test`;
  const password = "a long enough passphrase";
  await page.goto(`${h.BASE}/signup`);
  await page.getByLabel("Company name").fill("Expired Grounds Ltd");
  await page.getByLabel("Work email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("heading", { name: "Tender packs" }).waitFor();

  step("U4: clear the cookies, then click Upload on the Evidence page");
  await page.goto(`${h.BASE}/evidence`);
  await page.getByLabel("File (PDF, Word or text)").setInputFiles(path.join(h.FIX, "evidence1.txt"));
  await context.clearCookies();
  await page.getByRole("button", { name: "Upload" }).click();
  await page.waitForURL(/\/login\?reason=session-ended/);
  await page.getByText("Your session ended, please sign in again.").waitFor();

  step("U4: sign in again, clear the cookies, then click Create pack");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
  await page.goto(`${h.BASE}/packs`);
  await page.getByRole("heading", { name: "Tender packs" }).waitFor();
  await page.getByLabel("Pack title").fill("Too late pack");
  await context.clearCookies();
  await page.getByRole("button", { name: "Create pack" }).click();
  await page.waitForURL(/\/login\?reason=session-ended/);
  await page.getByText("Your session ended, please sign in again.").waitFor();
  assert.equal(await page.getByRole("heading", { name: "Sign in" }).count(), 1);

  step("U4: sign in again, open a pack with a confirmed checklist, clear the cookies, then click Draft the answers");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
  const packId = await h.createConfirmedPack(page, "Draft expiry pack", path.join(h.FIX, "tender.docx"), 2);
  await page.goto(`${h.BASE}/pack?id=${packId}`);
  const draft = page.getByRole("button", { name: "Draft the answers" });
  await draft.waitFor();
  await context.clearCookies();
  // The 401 must come from the Draft click itself, so the redirect that follows is proven to be its result.
  await Promise.all([page.waitForResponse((r) => r.request().method() === "POST" && new URL(r.url()).pathname === `/api/packs/${packId}/draft` && r.status() === 401), draft.click()]);
  await page.waitForURL(/\/login\?reason=session-ended/);
  await page.getByText("Your session ended, please sign in again.").waitFor();
});

// U2: a double click on each action button sends one server request.
const dblclick = () => h.runScenario("tender double click on actions (U2)", async ({ page, step }) => {
  const seen = countRequests(page, {
    upload: ["POST", /^\/api\/evidence\/documents$/],
    create: ["POST", /^\/api\/packs$/],
    packDoc: ["POST", /^\/api\/packs\/[^/]+\/documents$/],
    extract: ["POST", /\/extract$/],
    confirm: ["POST", /\/confirm$/],
    draft: ["POST", /\/draft$/],
    check: ["POST", /\/check$/],
    signoff: ["POST", /\/signoff$/],
    sample: ["POST", /^\/api\/sample-data$/],
  });
  const settle = async (key, expected, label) => { // a second request, if the page sent one, is in flight within this window
    await page.waitForTimeout(1500);
    assert.equal(seen[key], expected, `${label}: double click sent ${seen[key]} requests, expected ${expected}`);
  };

  await h.signUp(page, "Double Click Ltd");
  step("U2: Upload (evidence)");
  await page.goto(`${h.BASE}/evidence`);
  await page.getByLabel("File (PDF, Word or text)").setInputFiles(path.join(h.FIX, "evidence1.txt"));
  await page.getByRole("button", { name: "Upload" }).dblclick();
  await page.getByText(/Added: \d+ passages? (is|are) now available to cite\./).waitFor();
  await settle("upload", 1, "Upload");
  await h.uploadEvidence(page, path.join(h.FIX, "evidence2.txt"));

  step("U2: Create pack");
  await page.goto(`${h.BASE}/packs`);
  await page.getByLabel("Pack title").fill("Double click pack");
  await page.getByLabel(/Tender document/).setInputFiles(path.join(h.FIX, "tender.docx"));
  await page.getByRole("button", { name: "Create pack" }).dblclick();
  await page.getByRole("heading", { name: "Double click pack" }).waitFor();
  await settle("create", 1, "Create pack");
  await settle("packDoc", 1, "Create pack (tender upload)");
  const packId = new URL(page.url()).searchParams.get("id");

  step("U2: Find the requirements");
  await page.getByText("tender.docx").first().waitFor();
  await page.getByRole("button", { name: "Find the requirements" }).dblclick();
  await settle("extract", 1, "Find the requirements");
  await h.waitIdle(page, packId);

  step("U2: Confirm the checklist");
  await page.goto(`${h.BASE}/checklist?id=${packId}`);
  await page.getByRole("button", { name: "Confirm the checklist" }).waitFor({ timeout: h.LONG });
  await page.getByRole("button", { name: "Confirm the checklist" }).dblclick();
  await page.getByText(/Checklist confirmed \(2 items?/).waitFor();
  await settle("confirm", 1, "Confirm the checklist");

  step("U2: Draft the answers");
  await page.goto(`${h.BASE}/pack?id=${packId}`);
  await page.getByRole("button", { name: "Draft the answers" }).dblclick();
  await settle("draft", 1, "Draft the answers");
  await h.waitIdle(page, packId);

  step("U2: Check the claims");
  await page.goto(`${h.BASE}/pack?id=${packId}`);
  await page.getByRole("button", { name: "Check the claims" }).dblclick();
  await settle("check", 1, "Check the claims");
  await h.waitIdle(page, packId);

  step("U2: Sign off this pack");
  await page.goto(`${h.BASE}/coverage?id=${packId}`);
  await page.getByLabel("Responsibility statement").waitFor({ timeout: h.LONG });
  await page.getByLabel(/I have read this statement/).check();
  await page.getByLabel("Your full name").fill("Dana Reviewer");
  await page.getByRole("button", { name: "Sign off this pack" }).dblclick();
  await page.getByRole("button", { name: "Export Word document" }).waitFor();
  await settle("signoff", 1, "Sign off");
});

const sampleDblclick = () => h.runScenario("tender double click on sample data (U2)", async ({ page, step }) => {
  const seen = countRequests(page, { sample: ["POST", /^\/api\/sample-data$/] });
  await h.signUp(page, "Sample Double Ltd");
  await page.goto(`${h.BASE}/evidence`);
  step("U2: Try with sample data");
  await page.getByRole("button", { name: "Try with sample data" }).dblclick();
  await page.waitForURL(/\/pack\?id=/);
  await page.getByRole("heading", { name: /Harrowmere|pack/i }).first().waitFor();
  await page.waitForTimeout(1500);
  assert.equal(seen.sample, 1, `double click sent ${seen.sample} sample-data requests`);
  const packs = (await h.call(page, "GET", "/api/packs")).json.packs;
  assert.equal(packs.length, 1, `expected one sample pack, found ${packs.length}`);
});

(async () => {
  await offline();
  await slow();
  await isolation();
  await expired();
  await dblclick();
  await sampleDblclick();
})();
