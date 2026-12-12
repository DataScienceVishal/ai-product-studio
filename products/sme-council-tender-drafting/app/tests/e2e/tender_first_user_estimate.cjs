// T-385: combines two outputs of tender_first_user_timing.cjs into a user-time estimate for the demo pack.
//   node tender_first_user_estimate.cjs <demo.json> <clean.json>
// demo.json  (E2E_TIMING_MODE=demo)  supplies steps 1-4 (sign up, create pack, checklist, evidence): real demo pack and library.
// clean.json (E2E_TIMING_MODE=clean) supplies the fixed UI cost of steps 5-9 (draft, check, review, sign-off, export), because the
//            scripted AI cannot carry the demo pack past sign-off. Per-question costs are then scaled to the real S04 pack: 9 questions
//            (12 items) per backend/app/tender/sample/recorded_s04.json.
// Live-model time: reviews/A9-check.md (eval/results/R2.jsonl run 5f6a): extract 30.79 s; draft+claim check 30.55, 38.42, 31.66, 23.15, 32.23 s per question.
const fs = require("node:fs");
const [demoPath, cleanPath] = process.argv.slice(2);
const demo = JSON.parse(fs.readFileSync(demoPath, "utf8"));
const clean = JSON.parse(fs.readFileSync(cleanPath, "utf8"));
const NQ = 9;               // questions in the real S04 pack (recorded_s04.json)
const ANSWER_WORDS = 170;   // mean recorded draft is 168 words
const CLAIMS_WORDS = 90;    // claims table under an answer, assumed
const FLAGGED_PER_ANSWER = 1; // SPEC/landing FAQ: "expect to fix or attest about one sentence per answer"
const LIVE = { extract: 30.79, perQ: (30.55 + 38.42 + 31.66 + 23.15 + 32.23) / 5 };
const A = {                 // low / central / high
  wpm: [240, 220, 200], readUi: [0.3, 0.5, 1.0], readContent: [0.5, 0.8, 1.0],
  clickS: [2, 2.5, 3], pickS: [4, 6, 10], typeWpm: [50, 40, 30], pollS: [1.5, 1.5, 3],
  liveFactor: [0.8, 1.0, 1.5], judgeS: [10, 25, 60], // seconds to decide what to do with one flagged sentence
};
const r1 = (x) => Math.round(x * 10) / 10;
const get = (j, n) => j.steps.find((s) => s.name.startsWith(n));
const rows = (i) => {
  const out = [];
  const add = (step, s, extra = {}) => {
    const readS = ((s.readWords.ui + (extra.ui || 0)) * A.readUi[i] + (s.readWords.content + (extra.content || 0)) * A.readContent[i]) / A.wpm[i] * 60;
    const clicks = s.clicks + (extra.clicks || 0), picks = s.picks, chars = s.chars + (extra.chars || 0);
    const actS = clicks * A.clickS[i] + picks * A.pickS[i] + chars / 5 / A.typeWpm[i] * 60;
    const live = (extra.live || 0) * A.liveFactor[i] + (extra.poll ? A.pollS[i] : 0);
    const judge = (extra.judge || 0) * A.judgeS[i];
    out.push({ step, clicks, picks, chars, read_words_ui: s.readWords.ui + (extra.ui || 0), read_words_content: s.readWords.content + (extra.content || 0),
      read_s: r1(readS), act_s: r1(actS), model_wait_s: r1(live), judge_s: r1(judge), total_s: r1(readS + actS + live + judge) });
  };
  add("1 Sign up", get(demo, "1"));
  add("2 Create pack, upload tender", get(demo, "2"));
  add("3 Find requirements, confirm checklist", get(demo, "3"), { live: LIVE.extract, poll: true });
  add("4 Upload evidence (" + demo.result.evidence_files + " files)", get(demo, "4"));
  add("5 Draft the answers", get(clean, "5"), { live: NQ * LIVE.perQ / 2, poll: true });
  add("6 Check the claims", get(clean, "6"), { live: NQ * LIVE.perQ / 2, poll: true });
  const s7 = get(clean, "7"); // measured: 2 clicks per answer (open, back)
  add("7 Review the answers (" + NQ + ")", { ...s7, clicks: 0, readWords: { ui: 0, content: 0 } }, { clicks: NQ * 2, content: NQ * (ANSWER_WORDS + CLAIMS_WORDS) });
  const s8 = get(clean, "8"); // measured fixed cost of sign-off; plus one flagged sentence per answer: Attest, type a note, confirm
  add("8 Flagged claims, coverage, sign-off", s8, { clicks: NQ * FLAGGED_PER_ANSWER * 2, chars: NQ * FLAGGED_PER_ANSWER * 60, judge: NQ * FLAGGED_PER_ANSWER, content: NQ * 40 });
  add("9 Export Word document", get(clean, "9"));
  const sum = (k) => r1(out.reduce((a, r) => a + r[k], 0));
  return { rows: out, total_s: sum("total_s"), total_min: r1(sum("total_s") / 60), hands_on_min: r1((sum("total_s") - sum("model_wait_s")) / 60), model_wait_min: r1(sum("model_wait_s") / 60) };
};
const est = [0, 1, 2].map(rows);
const names = ["low", "central", "high"];
console.log("| Scenario | Total elapsed (min) | Hands-on, model wait excluded (min) | Model wait (min) | vs 10 min (DoD) | vs 15 min (A9) |\n|---|---|---|---|---|---|");
est.forEach((e, i) => console.log(`| ${names[i]} | ${e.total_min} | ${e.hands_on_min} | ${e.model_wait_min} | ${e.total_min <= 10 ? "within" : "over"} | ${e.total_min <= 15 ? "within" : "over"} |`));
console.log("\nCentral per-step:\n| Step | clicks | file picks | chars typed | words read (ui/content) | read s | act s | model wait s | judge s | total s |\n|---|---|---|---|---|---|---|---|---|---|");
est[1].rows.forEach((r) => console.log(`| ${r.step} | ${r.clicks} | ${r.picks} | ${r.chars} | ${r.read_words_ui}/${r.read_words_content} | ${r.read_s} | ${r.act_s} | ${r.model_wait_s} | ${r.judge_s} | ${r.total_s} |`));
const outPath = process.env.E2E_ESTIMATE_OUT;
if (outPath) fs.writeFileSync(outPath, JSON.stringify({ inputs: { demo: demoPath, clean: cleanPath }, NQ, ANSWER_WORDS, CLAIMS_WORDS, FLAGGED_PER_ANSWER, LIVE, assumptions: A, estimate: Object.fromEntries(names.map((n, i) => [n, est[i]])) }, null, 2));
