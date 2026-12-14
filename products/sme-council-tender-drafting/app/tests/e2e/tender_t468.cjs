// E2E (T-468 bug hunt) on the sample pack, ScriptedFakeAI only. Flag-first review edge cases: a flag that no longer exists
// (second tab), an expired session on the review page, a double click on Remove, and the 375px layout of the review card.
const assert = require("node:assert/strict");
const h = require("./helpers.cjs");

async function setup(page, company) {
  await h.signUp(page, company);
  const sample = await h.call(page, "POST", "/api/sample-data");
  assert.equal(sample.status, 201);
  const packId = sample.json.pack_id;
  const reqs = (await h.call(page, "GET", `/api/packs/${packId}/requirements`)).json.requirements;
  const flagged = [];
  // the first answer with an unsupported sentence on its latest draft
  for (const r of reqs.filter((x) => x.kind === "question")) {
    const c = (await h.call(page, "GET", `/api/requirements/${r.id}/claims`)).json;
    if ((c.claims || []).some((x) => x.verdict === "unsupported")) flagged.push(r.id);
  }
  assert.ok(flagged.length >= 1, "the sample should have a flagged answer");
  return { packId, reqId: flagged[0] };
}

const noRaw = (text) => assert.doesNotMatch(text, /stale_version|internal|undefined|\[object|Traceback|[0-9a-f]{8}-[0-9a-f]{4}-/i);

(async () => {
await h.runScenario("T-468 review page: stale flag, double click, expired session, 375px", async ({ page, context, step }) => {
  const { reqId } = await setup(page, "Hunt Ltd");
  const url = `${h.BASE}/draft?id=${reqId}`;
  const puts = [];
  page.on("request", (r) => { if (r.method() === "PUT" && /\/draft$/.test(new URL(r.url()).pathname)) puts.push(r.url()); });

  step("375px: the review card does not scroll the page sideways");
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto(url);
  await page.getByTestId("review-card").waitFor({ timeout: h.LONG });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert.ok(overflow <= 1, `page is ${overflow}px wider than the viewport at 375px`);
  await page.setViewportSize({ width: 1200, height: 900 });

  step("a flag that no longer exists: the same sentence is removed in a second tab, then here");
  const page2 = await context.newPage();
  await page.goto(url);
  await page.getByTestId("review-card").waitFor({ timeout: h.LONG });
  await page2.goto(url);
  await page2.getByTestId("review-card").waitFor({ timeout: h.LONG });  // both tabs now show the same flag
  await page2.getByRole("button", { name: /^Remove this sentence/ }).first().click();
  await page2.getByTestId("fixed-note").waitFor();
  const before = puts.length;
  await page.getByRole("button", { name: /^Remove this sentence/ }).first().click();
  await page.waitForTimeout(1500);
  const body = await page.locator("body").innerText();
  noRaw(body);
  assert.ok(puts.length > before, "no save request was made");
  assert.match(body, /changed|reload|latest|newer/i, `no plain message for a stale fix: ${body.slice(0, 600)}`);
});

await h.runScenario("T-468 double click on Remove sends one save", async ({ page, step }) => {
  const { reqId } = await setup(page, "Hunt Dbl Ltd");
  const puts = [];
  page.on("request", (r) => { if (r.method() === "PUT" && /\/draft$/.test(new URL(r.url()).pathname)) puts.push(r.url()); });
  step("double click on Remove sends one save");
  await page.goto(`${h.BASE}/draft?id=${reqId}`);
  await page.getByTestId("review-card").waitFor({ timeout: h.LONG });  // hard assertion: fails if the card never shows
  const remove = page.getByRole("button", { name: /^Remove this sentence/ }).first();
  await remove.waitFor({ timeout: h.LONG });
  // a real double click is two clicks ~40ms apart; page.dblclick() cannot finish because the button changes after the first
  await remove.evaluate(async (b) => { b.click(); await new Promise((r) => setTimeout(r, 40)); b.click(); });
  await page.waitForTimeout(1500);
  assert.equal(puts.length, 1, `double click sent ${puts.length} saves, expected exactly 1`);
});

await h.runScenario("T-468 expired session on the review page: Remove", async ({ page, context, step }) => {
  const { reqId } = await setup(page, "Hunt Two Ltd");
  const url = `${h.BASE}/draft?id=${reqId}`;
  step("expired session on the review page: Remove sends to sign-in with a message, no raw error");
  await page.goto(url);
  await page.getByTestId("review-card").waitFor({ timeout: h.LONG });
  if (await page.getByRole("button", { name: /^Remove this sentence/ }).count()) {
    await context.clearCookies();
    await page.getByRole("button", { name: /^Remove this sentence/ }).first().click();
    await page.waitForTimeout(1500);
    const t = await page.locator("body").innerText();
    noRaw(t);
    assert.match(t, /sign in|log in|session/i, `expected a sign-in prompt: ${t.slice(0, 300)}`);
  } else {
    assert.fail("no Remove button on a flagged answer");
  }
});

await h.runScenario("T-468 expired session on the review page: Rewrite", async ({ page, context, step }) => {
  const { reqId } = await setup(page, "Hunt Three Ltd");
  step("expired session: Rewrite then Save");
  await page.goto(`${h.BASE}/draft?id=${reqId}`);
  await page.getByTestId("review-card").waitFor({ timeout: h.LONG });
  await page.getByRole("button", { name: /^Rewrite this sentence/ }).first().click();
  const field = page.getByLabel(/^Your wording for/);
  await field.fill("A careful replacement sentence. [E-1]");
  await context.clearCookies();
  await page.getByRole("button", { name: /^Save the rewrite/ }).click();
  await page.waitForTimeout(1500);
  const t2 = await page.locator("body").innerText();
  noRaw(t2);
  assert.match(t2, /sign in|log in|session/i, `expected a sign-in prompt: ${t2.slice(0, 300)}`);
});
})();
