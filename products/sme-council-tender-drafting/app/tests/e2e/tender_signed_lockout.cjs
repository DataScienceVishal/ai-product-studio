// E2E (T-490): a pack signed off in a second tab. Tab A has the editor open, tab B signs off, tab A saves: a plain message,
// the editor closes, the unsaved text stays visible and Save is gone (B-488-2, merged in T-489). Then the signed-pack
// lockout: no Edit, Redraft or Check buttons on a signed answer, and the draft API refuses. Runs on ScriptedFakeAI.
const assert = require("node:assert/strict");
const path = require("node:path");
const h = require("./helpers.cjs");

h.runScenario("tender signed elsewhere and lockout", async ({ page, context, step }) => {
  step("setup: a drafted and checked pack");
  await h.signUp(page, "Lockout Grounds Ltd");
  const packId = await h.createConfirmedPack(page, "Lockout pack", path.join(h.FIX, "tender.docx"), 2);
  await page.goto(`${h.BASE}/evidence`);
  await page.getByRole("heading", { name: "Evidence library" }).waitFor();
  for (const name of ["evidence1.txt", "evidence2.txt"]) await h.uploadEvidence(page, path.join(h.FIX, name));
  await h.draftAll(page, packId);
  await h.checkAll(page, packId);

  step("tab A opens the editor on answer 1 and types a change");
  await page.goto(`${h.BASE}/pack?id=${packId}`);
  await page.getByRole("link", { name: "Open answer" }).first().click();
  await page.getByText(/^Draft \(version/).waitFor();
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const mine = "Tab A wrote this answer after the pack was signed off in tab B.";
  await page.getByLabel("Answer").fill(mine);

  step("tab B signs the pack off");
  const b = await context.newPage();
  b.setDefaultTimeout(30_000);
  await b.goto(`${h.BASE}/coverage?id=${packId}`);
  await b.getByLabel("Responsibility statement").waitFor({ timeout: h.LONG });
  await b.getByLabel(/I have read this statement/).check();
  await b.getByLabel("Your full name").fill("Alex Reviewer");
  await b.getByRole("button", { name: "Sign off this pack" }).click();
  await b.getByRole("button", { name: "Export Word document" }).waitFor();
  await b.close();

  step("tab A saves: plain message, the editor closes, Save is gone, the text is kept");
  await page.getByRole("button", { name: "Save as a new version" }).click();
  await page.getByText("This pack was signed off elsewhere.").first().waitFor();
  assert.equal(await page.getByRole("button", { name: "Save as a new version" }).count(), 0, "Save still offered");
  const lost = await page.getByTestId("lost-edit").innerText();
  assert.match(lost, /Your edit was not saved/);
  assert.equal(await page.getByTestId("lost-edit").locator("textarea").inputValue(), mine);
  const text = await page.locator("body").innerText();
  assert.doesNotMatch(text, /pack_locked|409|Conflict/);

  step("signed pack lockout: no Edit, Redraft or Check buttons after a reload (the API side is pinned by backend tests)");
  await page.reload();
  await page.getByText(/^Draft \(version/).waitFor();
  for (const name of ["Edit", "Redraft", "Check the claims"]) {
    assert.equal(await page.getByRole("button", { name, exact: true }).count(), 0, `${name} offered on a signed pack`);
  }
});
