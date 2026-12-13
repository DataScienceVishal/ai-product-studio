// T-385: first-time-user timing walkthrough of the core job, on ScriptedFakeAI (no model calls, no live spend).
// Drives the demo tender pack (demo-data/packs/S04) plus the 32-file demo evidence library the way a newcomer would:
// reach every screen by clicking visible links/buttons (no internal URLs), type into labelled fields.
// Records per step: machine wall time, clicks, file picks, typed characters, words of on-screen text on the screens the user lands on.
// Then computes a user-time estimate (low/central/high) from stated assumptions plus the recorded live-model time in reviews/A9-check.md.
// Run: [E2E_EVIDENCE_PICK=01,04,..] E2E_ONLY=tender_first_user_timing bash scripts/e2e.sh   (needs Postgres; see reviews/T-385-results.md)
// Env: E2E_TIMING_OUT = path for the JSON result (default test-results/first-user-timing.json, gitignored); E2E_TIMING_DUMP = dir for per-screen text dumps.
const { chromium } = require("playwright");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const BASE = process.env.E2E_BASE_URL || "http://127.0.0.1:4173";
const ROOT = process.env.TENDER_PRODUCT_DIR || path.resolve(__dirname, "../../..");
// E2E_TIMING_MODE=demo (default): the S04 demo pack and demo evidence. ScriptedFakeAI's heuristic mode extracts 15 items from S04 (a real model
// extracts about 9 questions), so drafting and checking all of them costs more tokens than the free trial's 30,000 a day. T-447: this mode
// therefore needs the API started with a larger trial allowance (operator settings, defaults unchanged elsewhere):
//   E2E_API_EXTRA_ENV="TRIAL_AI_DAILY_TOKENS=400000 TRIAL_AI_MONTHLY_TOKENS=1000000 AI_GLOBAL_DAILY_TOKENS=1000000" \
//   E2E_ONLY=tender_first_user_timing bash scripts/e2e.sh
// (AI_GLOBAL_DAILY_TOKENS is raised too because the trial pool is 50% of it and TRIAL_AI_DAILY_TOKENS may not exceed the pool; the fake AI costs nothing.)
// Without it the run fails at "Check the claims" with the server's ai_daily_cap_reached / drafting_incomplete refusal: that failure is real, not hidden.
// E2E_TIMING_MODE=clean: the e2e fixtures (2-question tender, 2 one-sentence evidence files, from E2E_FIXTURES) that the fake AI can
// carry all the way to export: measures the draft/check/review/sign-off/export UI path end to end.
const MODE = process.env.E2E_TIMING_MODE || "demo";
const FIX = process.env.E2E_FIXTURES;
const PACK = MODE === "clean" ? path.join(FIX, "tender.docx") : path.join(ROOT, "demo-data/packs/S04-cleaning-halls-and-toilets.docx");
const EVID = path.join(ROOT, "demo-data/evidence");
const OUT = process.env.E2E_TIMING_OUT || "test-results/first-user-timing.json";
const DUMP = process.env.E2E_TIMING_DUMP || "";
fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true });
const LONG = 180_000;

// ---- recorded live-model time (reviews/A9-check.md, eval/results/R2.jsonl run 5f6a, pack S04, 5 questions) ----
const LIVE = { extract_s: 30.79, per_question_draft_and_check_s: (30.55 + 38.42 + 31.66 + 23.15 + 32.23) / 5 };

const steps = [];
let cur = null;
const words = (t) => (t.trim().match(/\S+/g) || []).length;
function begin(name) { cur = { name, t0: Date.now(), clicks: 0, picks: 0, chars: 0, readWords: { ui: 0, content: 0 }, waitMs: 0, screens: [], notes: [] }; steps.push(cur); console.log(`- ${name}`); }
function end() { cur.machine_s = (Date.now() - cur.t0) / 1000; delete cur.t0; }

(async () => {
  const stage = fs.mkdtempSync(path.join(os.tmpdir(), "tender-first-user-"));
  // Since T-442 the Evidence uploader accepts .md and many files at once (findings F-1 and F-3), so the demo .md files are used as they are.
  // E2E_EVIDENCE_PICK="01,04,17" limits the library to those file numbers (default: all 32). Since T-441 the server allows 60 evidence
  // uploads an hour per firm (EVIDENCE_UPLOADS_PER_HOUR) plus 10 tender uploads (UPLOADS_PER_HOUR), separate buckets, so the full 32-file run fits (finding F-2).
  const pickList = (process.env.E2E_EVIDENCE_PICK || "").split(",").map((x) => x.trim()).filter(Boolean);
  const files = MODE === "clean" ? ["evidence1.txt", "evidence2.txt"] : fs.readdirSync(EVID).filter((f) => /^\d\d-.*\.md$/.test(f) && (!pickList.length || pickList.includes(f.slice(0, 2)))).sort();
  for (const f of files) fs.copyFileSync(path.join(MODE === "clean" ? FIX : EVID, f), path.join(stage, f));

  const browser = await chromium.launch();
  const page = await (await browser.newContext({ acceptDownloads: true, viewport: { width: 1280, height: 900 } })).newPage();
  page.setDefaultTimeout(30_000);
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const click = async (loc) => { cur.clicks++; await loc.click(); };
  const type = async (loc, text) => { cur.chars += text.length; await loc.fill(text); };
  const pick = async (loc, file) => { cur.picks++; await loc.setInputFiles(file); };
  // The user reads the screen they land on. kind: "ui" instructions/labels, "content" model output they must judge.
  const read = async (label, kind = "ui") => {
    await page.getByText("Loading…").first().waitFor({ state: "detached", timeout: 30_000 }).catch(() => {});
    const loc = page.locator("main").count().then((n) => (n ? page.locator("main") : page.locator("body")));
    const txt = await (await loc).innerText();
    const w = words(txt);
    cur.readWords[kind] += w; cur.screens.push({ label, kind, words: w });
    if (DUMP) { fs.mkdirSync(DUMP, { recursive: true }); fs.writeFileSync(path.join(DUMP, `${String(steps.length).padStart(2, "0")}-${label.replace(/\W+/g, "_")}.txt`), txt); }
    return txt;
  };
  // The page shows progress and refreshes on a 3 s poll; the harness polls the status endpoint instead and reloads once (a newcomer just watches).
  const idle = async (packId) => { for (let i = 0; i < 600; i++) { const st = await page.evaluate(async (id) => (await (await fetch(`/api/packs/${id}/status`)).json()), packId); if (!st.tasks.some((t) => t.status === "queued" || t.status === "running")) return; await page.waitForTimeout(250); } throw new Error("pack still busy after 150 s"); };
  const waitBg = async (fn) => { const t = Date.now(); await fn(); cur.waitMs += Date.now() - t; };
  const result = { status: "FAIL", blocked_at: null };
  try {
    // ---- 1 sign up (a newcomer arrives at the app address, is sent to Sign in, and finds "Create an account")
    begin("1 Sign up");
    await page.goto(BASE);
    await page.getByRole("link", { name: "Create an account" }).waitFor();
    await read("arrival (sign in)");
    await click(page.getByRole("link", { name: "Create an account" }));
    await read("signup form");
    await type(page.getByLabel("Company name"), "Harrowmere Facilities Ltd");
    await type(page.getByLabel("Work email"), `newcomer+${Date.now()}@e2e.test`);
    await type(page.getByLabel("Password"), "a long enough passphrase");
    await click(page.getByRole("button", { name: "Create account" }));
    await page.getByRole("heading", { name: "Tender packs" }).waitFor();
    await read("home after sign-up");
    end();

    // ---- 2 create the pack with the tender document
    begin("2 Create pack and upload tender");
    await click(page.getByRole("link", { name: "Open your tender packs" }).or(page.getByRole("button", { name: "Open your tender packs" })));
    await page.getByLabel("Pack title").waitFor();
    await read("packs page (first task)");
    await type(page.getByLabel("Pack title"), "Halls and toilets cleaning");
    await type(page.getByLabel("Buyer (council)"), "Pellwick Parish Council");
    await pick(page.getByLabel(/Tender document/), PACK);
    await click(page.getByRole("button", { name: "Create pack" }));
    await page.getByRole("heading", { name: "Halls and toilets cleaning" }).waitFor();
    await page.getByText(path.basename(PACK)).first().waitFor();
    const packId = new URL(page.url()).searchParams.get("id");
    await read("pack page");
    end();

    // ---- 3 find requirements and confirm the checklist
    begin("3 Find requirements and confirm checklist");
    await waitBg(async () => {
      await Promise.all([page.waitForResponse((r) => r.url().endsWith("/extract") && r.request().method() === "POST" && r.status() === 202), click(page.getByRole("button", { name: "Find the requirements" }))]);
      await page.getByRole("link", { name: "Review the checklist" }).waitFor({ timeout: LONG });
    });
    await click(page.getByRole("link", { name: "Review the checklist" }));
    await page.getByRole("heading", { name: "Checklist" }).waitFor();
    await waitBg(() => page.getByRole("button", { name: "Confirm the checklist" }).waitFor({ timeout: LONG }));
    const checklist = await read("checklist", "content");
    result.checklist_items = (await page.locator('[data-testid^="req-"]').count());
    result.question_items = (await page.locator('[data-testid^="req-"]').getByText("question", { exact: true }).count());
    await click(page.getByRole("button", { name: "Confirm the checklist" }));
    await page.getByText(/Checklist confirmed \(\d+ items?/).waitFor();
    const m = /Checklist confirmed \((\d+) items?/.exec(await page.locator("main").innerText());
    result.confirmed_items = m ? Number(m[1]) : null;
    end();

    // ---- 4 evidence library: choose every file in one pick (the picker is multi-select since T-442), one Upload click
    begin("4 Upload evidence");
    await click(page.getByRole("link", { name: "Evidence", exact: true }));
    await page.getByRole("heading", { name: "Evidence library" }).waitFor();
    await read("evidence library (empty)");
    const staged = fs.readdirSync(stage).sort();
    await pick(page.getByLabel(/^Files/), staged.map((f) => path.join(stage, f)));
    await click(page.getByRole("button", { name: "Upload" }));
    await page.getByText(/^Added( \d+ of \d+ files)?:/).waitFor({ timeout: 300_000 });
    if (await page.getByText(/not added \(see below\)|None of the \d+ files were added/).count()) throw new Error("some evidence files were refused: the timing run would measure a partial library");
    for (const f of staged) await page.getByRole("listitem").filter({ hasText: f }).first().waitFor();
    result.evidence_files = fs.readdirSync(stage).length;
    end();

    // ---- 5 draft the answers
    begin("5 Draft the answers");
    await click(page.getByRole("link", { name: "Tender packs" }));
    await click(page.getByRole("link", { name: "Halls and toilets cleaning" }));
    await page.getByRole("button", { name: "Draft the answers" }).waitFor();
    await read("pack page before drafting");
    await waitBg(async () => {
      await Promise.all([page.waitForResponse((r) => r.url().endsWith("/draft") && r.request().method() === "POST" && r.status() === 202), click(page.getByRole("button", { name: "Draft the answers" }))]);
      await idle(packId);
      await page.reload();
      await page.getByRole("button", { name: "Check the claims" }).waitFor({ timeout: LONG });
    });
    await read("pack page after drafting", "content");
    end();

    // ---- 6 check the claims
    begin("6 Check the claims");
    await waitBg(async () => {
      // T-447: the button waits, with a visible reason, while a confirmed question has no draft: report that reason (usually the trial's daily AI cap), not a 30 s timeout
      const checkBtn = page.getByRole("button", { name: "Check the claims" });
      for (let i = 0; i < 24 && (await checkBtn.isDisabled()); i++) await page.waitForTimeout(250); // the page refreshes on its poll
      if (await checkBtn.isDisabled()) throw new Error(`Check the claims is disabled: ${(await page.getByTestId("check-hint").innerText().catch(() => "no reason shown")).trim()} (see the script header: demo mode needs a larger trial allowance)`);
      const [checkRes] = await Promise.all([page.waitForResponse((r) => r.url().endsWith("/check") && r.request().method() === "POST"), click(page.getByRole("button", { name: "Check the claims" }))]);
      if (checkRes.status() !== 202) throw new Error(`Check the claims was refused: ${checkRes.status()} ${await checkRes.text()}`); // say why, not a 30 s timeout
      await idle(packId);
      await page.reload(); // the user would see the page refresh itself on its 3 s poll; reload replaces that wait
    });
    await read("pack page after check", "content");
    end();

    // ---- 7 review each answer
    begin("7 Review the answers");
    await page.getByRole("link", { name: "Open answer" }).first().waitFor();
    const nOpen = await page.getByRole("link", { name: "Open answer" }).count();
    result.answers = nOpen;
    for (let i = 0; i < nOpen; i++) {
      await click(page.getByRole("link", { name: "Open answer" }).nth(i));
      await page.getByText("Back to the pack").first().waitFor();
      await read(`answer ${i + 1}`, "content");
      await page.goBack();
      await page.getByRole("link", { name: "Open answer" }).first().waitFor();
    }
    end();

    // ---- 8 coverage, attest what the check flagged, sign off
    begin("8 Coverage, flagged claims, sign-off");
    await click(page.getByRole("link", { name: "Coverage and sign-off" }));
    await page.getByRole("heading", { name: "Coverage and sign-off" }).waitFor();
    await page.getByLabel("Responsibility statement").waitFor({ timeout: LONG });
    let cov = await read("coverage", "content");
    const blockMsg = async () => (await page.getByText("Sign-off is not possible yet:").count()) ? (await page.getByText("Sign-off is not possible yet:").first().locator("xpath=..").innerText()) : null;
    result.attest_clicked = 0;
    for (let guard = 0; guard < 500; guard++) {  // T-447: the fake AI's 15 junk items give well over 60 unsupported claims; attest every one (a real S04 pack has far fewer)
      const a = page.getByRole("button", { name: "Attest", exact: true });
      if (!(await a.count())) break;
      await click(a.first());
      await type(page.getByLabel(/Where does this fact come from/i).first(), "Checked against our own records by the account owner");
      await click(page.getByRole("button", { name: "Attest this sentence" }));
      result.attest_clicked++;
      await page.waitForTimeout(400);
    }
    result.block_reason_after_attest = await blockMsg();
    const signBtn = page.getByRole("button", { name: "Sign off this pack" });
    if (await page.getByLabel(/I have read this statement/).count() && !result.block_reason_after_attest) {
      await click(page.getByLabel(/I have read this statement/));
      await type(page.getByLabel("Your full name"), "Alex Reviewer");
      await click(signBtn);
      await page.getByRole("button", { name: "Export Word document" }).waitFor();
    }
    end();

    // ---- 9 export
    begin("9 Export Word document");
    if (await page.getByRole("button", { name: "Export Word document" }).count()) {
      const [dl] = await Promise.all([page.waitForEvent("download"), click(page.getByRole("button", { name: "Export Word document" }))]);
      result.export_file = dl.suggestedFilename();
      result.status = "PASS";
    } else {
      result.blocked_at = "8 sign-off / 9 export";
      cur.notes.push("export not reachable: " + (result.block_reason_after_attest || "no sign-off controls").replace(/\s+/g, " ").slice(0, 400));
      result.status = "BLOCKED";
    }
    end();
    if (errors.length) result.page_errors = errors;
  } catch (e) {
    result.error = e.message; result.url = page.url();
    if (cur && cur.t0) end();
    await page.screenshot({ path: OUT.replace(/\.json$/, ".png"), fullPage: true }).catch(() => {});
    console.error("TIMING FAIL:", e.message);
  } finally {
    await browser.close();
  }

  // ---- estimate ----
  const nq = result.question_items || 0; // only questions are drafted and checked
  const A = { // low / central / high
    wpm: [240, 220, 200], readUi: [0.3, 0.5, 1.0], readContent: [0.5, 0.8, 1.0],
    clickS: [2, 2.5, 3], pickS: [4, 6, 10], typeWpm: [50, 40, 30], pollS: [1.5, 1.5, 3],
    liveFactor: [0.8, 1.0, 1.5], attestS: [0, 25, 40], // attestS: extra seconds per flagged sentence handled beyond the clicks/typing already counted (judging the sentence)
  };
  const est = [0, 1, 2].map((i) => {
    const rows = steps.map((s) => {
      const readS = (s.readWords.ui * A.readUi[i] + s.readWords.content * A.readContent[i]) / A.wpm[i] * 60;
      const actS = s.clicks * A.clickS[i] + s.picks * A.pickS[i] + (s.chars / 5) / A.typeWpm[i] * 60;
      let live = 0;
      if (s.name.startsWith("3")) live = LIVE.extract_s * A.liveFactor[i] + A.pollS[i];
      if (s.name.startsWith("5")) live = nq * LIVE.per_question_draft_and_check_s * 0.5 * A.liveFactor[i] + A.pollS[i]; // A9 timed draft+check together: half each
      if (s.name.startsWith("6")) live = nq * LIVE.per_question_draft_and_check_s * 0.5 * A.liveFactor[i] + A.pollS[i];
      const judge = s.name.startsWith("8") ? (result.attest_clicked || 0) * A.attestS[i] : 0;
      return { step: s.name, read_s: round(readS), act_s: round(actS), live_model_s: round(live), judge_s: round(judge), total_s: round(readS + actS + live + judge) };
    });
    const sum = (k) => round(rows.reduce((a, r) => a + r[k], 0));
    return { rows, total_s: sum("total_s"), total_min: round(sum("total_s") / 60), excl_live_wait_min: round((sum("total_s") - sum("live_model_s")) / 60) };
  });
  function round(x) { return Math.round(x * 10) / 10; }
  const out = { mode: MODE, when: new Date().toISOString(), result, live_basis: LIVE, assumptions: A, question_count: nq,
    steps: steps.map((s) => ({ ...s, wait_s: round(s.waitMs / 1000), waitMs: undefined })),
    machine_total_s: round(steps.reduce((a, s) => a + (s.machine_s || 0), 0)),
    estimate: { low: est[0], central: est[1], high: est[2] },
    vs_10min: est.map((e) => e.total_min <= 10), vs_15min: est.map((e) => e.total_min <= 15) };
  fs.writeFileSync(OUT, JSON.stringify(out, null, 2));
  console.log("\nstep | machine_s | clicks | picks | chars | words(ui/content)");
  for (const s of steps) console.log(`${s.name} | ${round(s.machine_s)} | ${s.clicks} | ${s.picks} | ${s.chars} | ${s.readWords.ui}/${s.readWords.content}`);
  console.log(`status=${result.status} items=${result.confirmed_items} answers=${result.answers} attested=${result.attest_clicked} machine_total_s=${out.machine_total_s}`);
  console.log(`estimate minutes (low/central/high): ${est.map((e) => e.total_min).join(" / ")}  (excl. live model wait: ${est.map((e) => e.excl_live_wait_min).join(" / ")})`);
  if (result.blocked_at) console.log("BLOCKED:", result.block_reason_after_attest);
  if (result.status === "FAIL") process.exitCode = 1;
  fs.rmSync(stage, { recursive: true, force: true });
})();
