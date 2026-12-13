// E2E (T-452): the flag-first review in a real browser, on ScriptedFakeAI (fixtures in $E2E_FIXTURES, the same two questions as tender_flow).
// The fake AI marks a sentence "unsupported" when its figures or names are not in the cited passage, so an edited-in sentence that
// cites nothing is flagged. Two answers are flagged: one is fixed with Remove this sentence, one with Rewrite; then re-check and sign off.
// T-459: answer 2 keeps its drafted sentence(s) and has the flagged one added in front, so Rewrite runs on a multi-sentence answer
// (the fake claim check handles a cite after the full stop and abbreviations) and must leave the other sentence untouched.
const assert = require("node:assert/strict");
const path = require("node:path");
const h = require("./helpers.cjs");

h.runScenario("tender flag-first review: remove, rewrite, re-check, sign-off", async ({ page, step }) => {
  step("setup: 2 questions, evidence for both, drafted and checked clean");
  await h.signUp(page, "Flag First Ltd");
  const packId = await h.createConfirmedPack(page, "Flag first pack", path.join(h.FIX, "tender.docx"), 2);
  await page.goto(`${h.BASE}/evidence`);
  await page.getByRole("heading", { name: "Evidence library" }).waitFor();
  for (const name of ["evidence1.txt", "evidence2.txt"]) await h.uploadEvidence(page, path.join(h.FIX, name));
  await h.draftAll(page, packId);
  const open = async (n) => {
    await page.goto(`${h.BASE}/pack?id=${packId}`);
    await page.getByRole("link", { name: "Open answer" }).nth(n - 1).click();
    await page.getByRole("heading", { name: new RegExp(`${n}`) }).first().waitFor();
    await page.getByText(/^Draft \(version/).waitFor();
  };
  const flagIn = async (n, sentence, keepAnswer) => {  // the user adds (or writes) a sentence with a figure the evidence does not hold
    await open(n);
    await page.getByRole("button", { name: "Edit", exact: true }).click();
    const box = page.getByLabel("Answer");
    await box.fill(keepAnswer ? sentence + " " + (await box.inputValue()) : sentence);
    await page.getByRole("button", { name: "Save as a new version" }).click();
    await page.getByText(/edited by you/).first().waitFor();
  };
  await flagIn(1, "We hold ISO 9001 certification across 77 depots.", true);
  await flagIn(2, "We employ 500 divers across 31 regions.", true);
  await h.checkAll(page, packId);

  step("answer 1: the review card lists one flagged sentence and links to the next answer");
  await open(1);
  await page.getByRole("heading", { name: "To review: 1 sentence" }).waitFor({ timeout: h.LONG });
  const item = page.getByTestId("review-item");
  assert.equal(await item.count(), 1);
  assert.match(await item.innerText(), /77 depots/);
  assert.equal(await item.getAttribute("data-verdict"), "unsupported");
  await page.getByTestId("next-review").getByRole("link", { name: /Next answer to review \(1 left\)/ }).waitFor();

  step("one-click Remove: the sentence goes, the card says nothing is left and asks for a re-check");
  await page.getByRole("button", { name: /^Remove this sentence/ }).click();
  await page.getByRole("heading", { name: /No flagged sentences left/ }).waitFor();
  await page.getByTestId("fixed-note").waitFor();
  assert.doesNotMatch(await page.locator("body").innerText(), /77 depots/);
  const nextLink = page.getByTestId("next-review").getByRole("link", { name: /Next answer to review \(1 left\)/ });
  await nextLink.click();

  step("answer 2: Rewrite the flagged sentence");
  await page.getByRole("heading", { name: "To review: 1 sentence" }).waitFor();
  assert.equal(await page.getByTestId("review-item").count(), 1, "only the added sentence is flagged; the drafted one stays clean");
  assert.match(await page.getByTestId("review-item").innerText(), /500 divers/);
  await page.getByRole("button", { name: /^Rewrite this sentence/ }).click();
  await page.getByLabel(/^Your wording for/).fill("Our environmental and social value commitments include 12 apprenticeships. [E-2]");
  await page.getByRole("button", { name: /^Save the rewrite/ }).click();
  await page.getByRole("heading", { name: /No flagged sentences left/ }).waitFor();
  await page.getByText("No other answers have flagged sentences.").waitFor();
  assert.doesNotMatch(await page.locator("body").innerText(), /500 divers/);
  assert.match(await page.locator("body").innerText(), /12 apprenticeships/);
  await page.getByRole("button", { name: "Edit", exact: true }).click();
  const final2 = await page.getByLabel("Answer").inputValue();
  assert.ok(final2.includes("recycling 90 percent"), `answer 2 should still be multi-sentence: ${final2}`);
  assert.match(final2, /^Our environmental and social value commitments include 12 apprenticeships\. \[E-2\] Our environmental .*recycling 90 percent/);
  await page.getByRole("button", { name: /Cancel/ }).click();

  step("re-check: no flags anywhere and the sign-off opens");
  await h.checkAll(page, packId);
  await open(1);
  await page.getByText("No other answers have flagged sentences.").waitFor({ timeout: h.LONG });
  assert.equal(await page.getByTestId("review-card").count(), 0, "review card still shown after the re-check");
  await page.goto(`${h.BASE}/coverage?id=${packId}`);
  await page.getByLabel("Responsibility statement").waitFor({ timeout: h.LONG });
  await page.getByLabel(/I have read this statement/).check();
  await page.getByLabel("Your full name").fill("Alex Reviewer");
  const signOff = page.getByRole("button", { name: "Sign off this pack" });
  await signOff.waitFor();
  assert.equal(await signOff.isDisabled(), false, "sign-off should be open once every flag is fixed and re-checked");
  await signOff.click();
  await page.getByRole("button", { name: "Export Word document" }).waitFor();
});
