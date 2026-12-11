// E2E (T-398): Indic names in the exported .docx (TESTPLAN L4), double-click Export (U3), Urdu direction check (L5), and the
// sample pack's path to export (C10). ScriptedFakeAI (heuristic mode: one clean sentence per evidence passage gives only
// supported claims, so a pack really passes the real claim check and the real export gate). No model calls.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const h = require("./helpers.cjs");

const COMPANY = "भारत ग्राउंड्स लिमिटेड – சென்னை பசுமை";
const SIGNER = "अनीता कुमारी – கார்த்திகா";

// The text of every word/*.xml part of a .docx, joined: the exact strings stored in the file, not what python-docx reconstructs.
function docxXml(file) {
  const code = `
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
sys.stdout.reconfigure(encoding="utf-8")
print("\\n".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("word/") and n.endswith(".xml")))
`;
  return execFileSync(h.PYTHON || "python3", ["-I", "-c", code, file], { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 });
}

async function readyToSign(page, packId, reviewer) {
  await page.goto(`${h.BASE}/coverage?id=${packId}`);
  await page.getByLabel("Responsibility statement").waitFor({ timeout: h.LONG });
  await page.getByLabel(/I have read this statement/).check();
  await page.getByLabel("Your full name").fill(reviewer);
  await page.getByRole("button", { name: "Sign off this pack" }).click();
  await page.getByRole("button", { name: "Export Word document" }).waitFor();
}

const indic = () => h.runScenario("tender export indic and double click", async ({ page, step }) => {
  const fx = path.join(h.FIX, "indic");
  await h.signUp(page, COMPANY);
  const packId = await h.createConfirmedPack(page, "Indic pack", path.join(fx, "tender.docx"), 2);
  await page.goto(`${h.BASE}/evidence`);
  await page.getByRole("heading", { name: "Evidence library" }).waitFor();
  for (const name of ["evidence1.txt", "evidence2.txt"]) await h.uploadEvidence(page, path.join(fx, name));
  await h.draftAll(page, packId);
  await h.checkAll(page, packId);
  await page.getByText("Ready to sign off").first().waitFor({ timeout: h.LONG });

  step("sign off with a Devanagari + Tamil name; U3: double-click Export");
  await readyToSign(page, packId, SIGNER);
  const exportRequests = [];
  page.on("request", (r) => { if (r.url().endsWith(`/api/packs/${packId}/export`)) exportRequests.push(r.method()); });
  const downloads = [];
  page.on("download", (d) => downloads.push(d));
  await page.getByRole("button", { name: "Export Word document" }).dblclick();
  await page.getByText("The Word document was downloaded.").waitFor();
  await page.waitForTimeout(1500); // a second request, if the page sent one, would be in flight by now
  // U3 decision: the busy button must stop the second click, so exactly one request and one download.
  assert.equal(exportRequests.length, 1, `double-click sent ${exportRequests.length} export requests: ${exportRequests}`);
  assert.equal(downloads.length, 1, `double-click gave ${downloads.length} downloads`);
  const file = path.join(h.FIX, "indic-export.docx");
  await downloads[0].saveAs(file);

  step("L4: the exact Indic strings are in the .docx XML (header, company line, body)");
  const xml = docxXml(file);
  assert.ok(xml.includes(`reviewed by ${SIGNER}`), "signer name not intact in the header XML");
  assert.ok(xml.includes(COMPANY), "company name not intact in the document XML");
  for (const want of ["हमारी सुरक्षा नीति और कर्मचारी प्रशिक्षण 2025 में मंज़ूर हुआ", "எங்கள் சமூக மதிப்பு உறுதிமொழிகள் 12 பயிற்சிகளை உள்ளடக்கியவை"]) {
    assert.ok(xml.includes(want), `answer text not intact: ${want}`);
  }
  assert.doesNotMatch(xml, /�|\?\?\?/, "replacement characters in the export");
  const doc = h.readDocx(file);
  assert.ok(doc.header.includes(`reviewed by ${SIGNER}`), `header: ${doc.header}`);
  assert.ok(doc.body.includes(COMPANY), `company line: ${doc.body.slice(0, 200)}`);

  step("U3: a second export (a fresh click) gives a file with identical content");
  const [again] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Export Word document" }).click()]);
  const file2 = path.join(h.FIX, "indic-export2.docx");
  await again.saveAs(file2);
  assert.equal(docxXml(file2), xml, "repeat export differs");
});

// L5: does Urdu draft text get dir="auto" or rtl anywhere? The app has no direction handling: record as a GAP, do not add a feature.
const urdu = () => h.runScenario("tender urdu direction (L5 probe)", async ({ page, step }) => {
  const fx = path.join(h.FIX, "indic");
  await h.signUp(page, "Urdu Grounds Ltd");
  const packId = await h.createConfirmedPack(page, "Urdu pack", path.join(fx, "tender-urdu.docx"), 1);
  await page.goto(`${h.BASE}/evidence`);
  await h.uploadEvidence(page, path.join(fx, "evidence-urdu.txt"));
  await h.draftAll(page, packId);
  await page.getByRole("link", { name: "Open answer" }).first().click();
  await page.getByText(/ہماری حفاظتی پالیسی/).first().waitFor();
  step("L5: Urdu draft shown intact; direction attributes recorded");
  const dirs = await page.evaluate(() => [...document.querySelectorAll("[dir]")].map((e) => e.getAttribute("dir")));
  console.log(`  L5 finding: elements with a dir attribute on the answer page: ${JSON.stringify(dirs)}`);
  const hasRtl = dirs.some((d) => d === "rtl" || d === "auto");
  // Not asserted either way: this test pins the CURRENT behaviour so a change is noticed. TESTPLAN L5 says GAP.
  assert.equal(hasRtl, false, "the app now sets dir on Urdu text: update TESTPLAN L5 and turn this probe into an assertion of rtl");
});

// C10: the sample pack. Even after the fake AI redrafts and rechecks all 12 questions, the sample's multi-sentence prose evidence leaves
// unsupported claims, so sign-off and export stay blocked. This pins that behaviour (the real claim check is not weakened to get past it).
const sample = () => h.runScenario("tender sample pack to export (C10)", async ({ page, step }) => {
  await h.signUp(page, "Sample Walker Ltd");
  await page.goto(`${h.BASE}/evidence`);
  await page.getByRole("button", { name: /Try with sample data/ }).click();
  await page.waitForURL(/\/pack\?id=/);
  const packId = new URL(page.url()).searchParams.get("id");
  assert.ok(packId, "no sample pack id");
  step("C10 probe: let the fake AI redraft and recheck every sample question");
  await h.draftAll(page, packId);
  await h.checkAll(page, packId);
  const cov = (await h.call(page, "GET", `/api/packs/${packId}/coverage`)).json;
  const open = cov.rows.filter((r) => !r.covered).map((r) => `${r.ref}: answered=${r.answered} checked=${r.checked} claims=${JSON.stringify(r.claims)}`);
  console.log(`  sample after fake redraft: ${cov.rows.length} questions, not covered: ${JSON.stringify(open)}; other keys: ${Object.keys(cov)}; blockers: ${JSON.stringify(cov.blockers)}`);
  await page.goto(`${h.BASE}/coverage?id=${packId}`);
  await page.getByRole("heading", { name: "Coverage and sign-off" }).waitFor();
  await page.goto(`${h.BASE}/coverage?id=${packId}`);
  await page.getByRole("heading", { name: "Coverage and sign-off" }).waitFor();
  await page.waitForTimeout(2000);
  const text = await page.locator("body").innerText();
  step("C10 stays blocked: unsupported claims remain, so sign-off stays shut and there is no export button");
  assert.match(text, /unsupported/i, "expected unsupported claims in the sample coverage table (heuristic fake cannot support its prose evidence)");
  assert.equal(await page.getByRole("button", { name: "Export Word document" }).count(), 0, "sample pack is exportable now: update TESTPLAN C10");
  assert.equal(await page.getByRole("button", { name: "Sign off this pack" }).isDisabled().catch(() => true), true, "sign-off should be shut");
});

(async () => { await indic(); await urdu(); await sample(); })();
