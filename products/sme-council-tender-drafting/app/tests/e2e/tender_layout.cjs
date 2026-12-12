// E2E: at 375px wide a very long unbroken company name, pack title, buyer or filename must not widen the page (T-384 B-8),
// and the Coverage table scrolls inside its own region (T-396 B-1). Set E2E_SHOT_DIR to also save the Coverage screenshot.
const assert = require("node:assert/strict");
const path = require("node:path");
const h = require("./helpers.cjs");

h.runScenario("tender layout at 375px", async ({ page, step }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  const wide = async (label) => {
    const w = await page.evaluate(() => ({ doc: document.documentElement.scrollWidth, view: window.innerWidth }));
    assert.ok(w.doc <= w.view, `${label}: page is ${w.doc}px wide in a ${w.view}px window`);
  };

  step("sign up with a 110-character company name that has no spaces");
  await h.signUp(page, "C".repeat(110));
  await wide("packs page, long company name");

  const sample = await h.call(page, "POST", "/api/sample-data"); // first: it is refused once the library has files
  assert.equal(sample.status, 201);

  step("a 240-character filename on the Evidence page");
  const filename = "f".repeat(236) + ".txt";
  const status = await page.evaluate(async (name) => {
    const form = new FormData();
    form.append("file", new File(["Our quality policy is reviewed every year."], name, { type: "text/plain" }));
    form.append("category", "policy");
    return (await fetch("/api/evidence/documents", { method: "POST", body: form, headers: { "X-Requested-With": "fetch" } })).status;
  }, filename);
  assert.equal(status, 201);
  await page.goto(`${h.BASE}/evidence`);
  await page.getByText(filename.slice(0, 40)).first().waitFor();
  await wide("evidence page, long filename");

  step("a pack with a 190-character title and buyer");
  const made = await h.call(page, "POST", "/api/packs", { title: "T".repeat(190), buyer: "B".repeat(190) });
  assert.equal(made.status, 201);
  await page.goto(`${h.BASE}/packs`);
  await page.getByRole("link", { name: "T".repeat(190) }).waitFor();
  await wide("packs list, long title and buyer");
  await page.goto(`${h.BASE}/pack?id=${made.json.id}`);
  await page.getByRole("heading", { name: "T".repeat(190) }).waitFor();
  await wide("pack page, long title and buyer");

  step("Coverage page of the sample pack: no sideways page scroll, the table scrolls in its own region");
  await page.goto(`${h.BASE}/coverage?id=${sample.json.pack_id}`);
  await page.getByRole("region").first().waitFor();
  await page.getByRole("table").waitFor();
  await wide("coverage page");
  if (process.env.E2E_SHOT_DIR) await page.screenshot({ path: path.join(process.env.E2E_SHOT_DIR, "T-397b-coverage-375.png"), fullPage: true });

  step("U1: every route with the sample pack at 375px: no sideways page scroll, and the page's own heading is shown");
  const reqs = await h.call(page, "GET", `/api/packs/${sample.json.pack_id}/requirements`);
  assert.equal(reqs.status, 200);
  const question = reqs.json.requirements.find((r) => r.kind === "question");
  assert.ok(question, "sample pack has no question");
  const routes = [["/", null], ["/packs", "Tender packs"], [`/pack?id=${sample.json.pack_id}`, null], [`/checklist?id=${sample.json.pack_id}`, null],
    [`/draft?id=${question.id}`, null], [`/coverage?id=${sample.json.pack_id}`, "Coverage and sign-off"], ["/evidence", "Evidence library"],
    ["/settings", null], ["/team", null], ["/help", null], ["/welcome", null]];
  for (const [route, heading] of routes) {
    await page.goto(`${h.BASE}${route}`);
    await page.getByRole("heading").first().waitFor();
    if (heading) await page.getByRole("heading", { name: heading }).waitFor();
    // Measure the loaded page, not a placeholder. A page can show several "Loading…" at once (a strict locator would throw),
    // so wait until no text node anywhere contains it. The overflow check below still runs on the settled page.
    await page.waitForFunction(() => !document.body.innerText.includes("Loading…"), null, { timeout: 30_000 });
    await wide(`route ${route}`);
  }
});
