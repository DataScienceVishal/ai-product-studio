# Review: T-239, claim-checker rule 3b (`added_purpose_missing`)

Branch `p/sme-council-tender-drafting/T-239`, head reviewed 0096104, against origin/main. Reviewer: `reviewer` agent. No model call, no spend.

**Verdict: CHANGES.** The two fixes are small: the stemmer and the trigger cue. The replay numbers reproduce exactly, and the scope and frozen-results hygiene are clean.

## What I verified

- **Suite:** fresh Postgres 16 cluster, python3.13 venv from `requirements-dev.txt` (hashes), Azure env unset, `cd app/backend && pytest -q -o addopts=""`. Result: **1974 passed, 1 skipped, 0 failed** (294 s). This matches the builder's figures.
- **Replay** (offline, `eval.replay_checker.e4/e2` with `RESULTS = eval/results/L3`, scenario A, run on origin/main and on the branch):
  - E4: A6a 40/40 before and after. False-flag rate 10/130 (0.0769) before and after.
  - E2: 505 claims. Flags went from 45 to 47, and drafts with zero flags from 22 to 21. No flag was removed. The two new flags are S05 Q12 (sheet row 44, a true positive) and S05 Q8 ("performance and objectives are reviewed", arguably a false flag, as disclosed).
  - All six A6c rows (10, 11, 33, 44, 68, 69) are flagged after the change.
  - None of the qa-yes rows is newly flagged. One mismatch: my count of qa-yes rows in `eval/results/L3/E2.review_sheet.qa.csv` is **111** (111 yes, 7 no via `csv.DictReader`), not the 94 in the report. The conclusion holds either way, but please state where 94 comes from or correct it.
- **Frozen results:** `git diff origin/main...HEAD -- eval/` is empty, so `eval/results/**`, `ledger.jsonl` and `budget.json` are untouched. The EVAL.md change is one appended, dated amendment that says "applies to the next freeze; L3 results stand" and does not change the recorded A6c of 6. The prompt and SHA are unchanged.
- **Narrowness:** the rule only runs on cited claims that passed the earlier rules, and its `elif` comes before `quote_big_enough`. Any claim without a cue is untouched.

## Critical issues

1. **`_stem` turns "-es" verbs into different stems, so backed paraphrases are flagged** (`app/backend/app/tender/claimcheck.py`, `_stem`, around lines 408-413).
   - **What happens:** "ensures" becomes `ensur` while "ensure" stays `ensure`. The same split happens for reduce/reduces, guarantee/guarantees, demonstrate/demonstrates and assure/assures, which are exactly the `_PURPOSE_VERB` cue verbs.
   - **Reproduced:** `added_purpose_missing("Supervisors inspect weekly to ensure the specification is met.", "Supervisors inspect weekly, which ensures the specification is met.")` returns `['to ensure the specification is met']`. `"We recycle to reduce waste."` against `"Recycling reduces waste."` is flagged the same way.
   - **Why it matters:** an `unsupported` verdict blocks the draft, so the checker raises a false alarm on a claim its own passage backs. This is the false-flag cost the rule was meant to avoid.
   - **Why the tests miss it:** every negative test uses a passage worded identically to the claim.
   - **Fix:** strip "es" only after s/x/z/ch/sh, otherwise strip "s" alone; or drop a trailing "e" after stemming on both sides. Add negative tests for the inflected forms ("which ensures", "reduces", "logged" against "log").
2. **The trigger cue requires "miss" even when the claim says "not met"** (`_cue_stems`, the trigger branch, which returns `["miss"] + subject`).
   - **What happens:** the regex accepts "not met", but the backing check only accepts miss/breach/fail/exceed.
   - **Reproduced:** `"If a KPI is not met we raise a corrective action."` against the identical passage `"Where a KPI is not met we raise a corrective action."` is flagged. That is a word-for-word backed claim being blocked. Separately, "failure" in a passage stems to `failure` and does not satisfy `fail`.
   - **Fix:** derive the required stem from the matched outcome word ("not met" should require `met`/`meet`, "missed" should require `miss`), and add `failure` to the synonyms. Add a negative test for "not met".

## Suggestions (not blocking)

- **Regex cost:** the trigger regex runs `\s+(?:is|...)?\s*`, and two adjacent whitespace quantifiers make it quadratic on long whitespace runs. "if the target" followed by 5,000 spaces takes 0.5 s, and with 20,000 spaces it takes 9 s. Real claim spans are short, so this is low risk, but `\s+(?:(?:is|are|...)\s+)?` removes the ambiguity. The other cues are bounded at 80 characters, or 1 to 3 words, and are fine.
- **Passive cue:** this is the only route that catches row 44, and it produces the one arguable false flag (S05 Q8). Word order alone cannot separate "incidents are reviewed" from "Review the system ... objectives". Keeping it is defensible; the Studio Lead should note the trade-off when the next freeze is set.
- **Report count:** `T-239-replay.md` says "16 positive/negative cases". The file holds 18 (6 probes, 10 negatives, 2 others), which matches NEXT.md. Correct the report.
- **Stemmer reuse:** `_stem` and `_SYNONYMS` are local to rule 3b. If another rule later needs stemming, move them next to `match_tokens` so both sides of every comparison share one normaliser.
- **Disclosed limits:** the cue list is in-sample, so the 6/6 catch rate is not evidence of generalisation. The 13 new flags in the L2 out-of-sample read were judged on claim text only. A spot check of those 13 against their passages would give a real out-of-sample precision figure before the next freeze.

## What must change for PASS

Fix issues 1 and 2, add negative tests for inflected cue verbs and for "not met", re-run the L3 replay (A6a, E4 false-flag, E2 flags, qa-yes) and the full suite, and correct the 16/94 figures in the report.

---

## Re-review of head b5ec9de (review fixes)

**Verdict: PASS.**

### How I checked it

- **Suite:** fresh Postgres 16, python3.13, Azure env unset, run on b5ec9de. Result: **1983 passed, 1 skipped, 0 failed**. The T-239 file holds 27 tests.
- **Replay** (offline, same harness as before):
  - E4: A6a 40/40, false-flag 10/130.
  - E2: 47 flags. The set of flagged claims is identical to 0096104: 2 new against main, 0 removed.
  - All six rows (10, 11, 33, 44, 68, 69) are still caught. 0 of the 111 qa-yes rows on the sheet are newly flagged.
  - The report now explains the 94: these are the cited yes rows among sheet rows 1-100, and the gap-marker rows are excluded.
- **Frozen results:** `eval/` still has no diff against main.

### The two issues from the first review

1. **Stemmer, fixed.** "ensures/ensure", "reduces/reduce", "guarantees" and "demonstrates" all now reduce to the same stem on both sides. `_present` now stems the synonyms as well. Unchanged cases still behave: "logged/log", processes, "to comply with COSHH" (still flagged when the passage lacks it), and the passive cases.
2. **Trigger cue, fixed.** The required word now follows the claim's own outcome word: "not met" needs met/meet, and "fails" is satisfied by "failure". A claim saying "not met" against a passage that never states it is still flagged. "Missed" is still not backed by "failure", which is correct because the outcome is different.

### Regex timing

The trigger regex is now linear: 0.03 s at 20k spaces and 0.13 s at 100k.

### Residual (not blocking)

- **Single-s words:** a word ending in a single "s" that takes "-es" in the plural still splits. For example, "Statuses are reviewed" against "Status reviewed" is flagged ("status" becomes `status`, but "status" itself becomes `statu`). The same applies to bus, gas and bonus. This is rare in this domain.
- **Timing test:** the 0.5 s bound could be flaky on a very slow CI runner. Loosen it if it ever trips.
