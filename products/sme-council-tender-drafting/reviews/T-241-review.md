# T-241 review: wider claim-checker cues (branch p/sme-council-tender-drafting/T-241, head a5a6cf4)

**Verdict: CHANGES.**

The code is tidy, offline and in scope, the suite is green, and the replay numbers reproduce exactly. Four things need fixing before merge:

1. The "held-out" split is contaminated, and the report calls it clean.
2. The absolute cue falsely flags fully backed claims in L3 E2. These flags are real and were not disclosed.
3. "every six months" is treated as an absolute.
4. `absolute_missing` is quadratic.

## What I verified (evidence)

- **Suite:** I ran it on the exact head a5a6cf4 in a clean worktree, with Postgres 16 (role studio/studio, per-run fresh database from conftest), python3.13 and the Azure env unset, using `cd app/backend && pytest -q -o addopts=""`. Result: **2045 passed, 1 skipped, 0 failed** (403 s). This matches the builder's figures.
- **Scope:** `git diff main...a5a6cf4` touches `claimcheck.py`, two test files, `eval/replay_sheet.py` (new), EVAL.md (one dated amendment, appended), NEXT.md and the replay report. It does not touch `eval/results/**`, `ledger.jsonl`, `budget.json`, `state/`, prompt specs or SHAs. No model call is reachable from the change.
- **replay_sheet** (`PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.replay_sheet --rows`). All numbers reproduce exactly:
  - L2, S and F variants: A6c caught base 8/28, t239 9/28, t241 16/28. Tune 9/11, held-out 7/17.
  - New flags on qa-supported rows vs t239: 3/72 (S, rows 51, 62, 75) and 2/72 (F).
  - L3: 0/94 new, A6c 6/6.
- **replay_checker** (`e4`/`e2` with `RESULTS = eval/results/L3`, scenario A, run on main and on the branch):
  - E4: A6a 40/40 and false-flag 10/130 (0.0769) on both. Bar met.
  - **E2: flags 47 to 49** (drafts with zero flags 21 to 21). The report does not mention this; see issue 2.
- **Timing test:** robustly fixed, not weakened. It now takes the best of three runs at 10k and 40k characters and requires `big < 10 * max(small, 2 ms)` and `big < 5 s`. Measured: about 4x per 4x input on the T-239 trigger, so it still separates linear (4x) from quadratic (16x). However, it covers only the T-239 trigger regex, not the new code (see issue 4).
- **Regexes:** none of the new patterns can backtrack catastrophically. Bounded `{0,80}`, `{1,200}` and the optional single `(?:\w+\s+)?` are all linear on long whitespace, repeated quotes and repeated "used for" (ratio about 3 to 4 per 4x input).

## Critical issues

### 1. The held-out rows 51-100 are not held out, and the report calls them "the honest figure"
- **Where:** `reviews/T-241-replay.md` ("Held-out is the honest figure: 7/17") and the EVAL.md amendment ("rows 51-100 are the held-out read").
- **Why it matters:** the cue families were chosen before the split existed. T-240 (`reviews/T-240-oos-replay.md`, "Escapes") catalogued misses across all 28 A6c rows, including held-out rows 61 ("used for reporting"), 63 ("inform rota adjustments"), 95 ("linked to follow-up"), 87, 88 and 98. It then recommended exactly the cue list built here, including "compiled monthly", which is row 61's qa note.
  - The unit tests mirror held-out rows. "The KPI dataset is used for reporting to the client" is row 61. "Relief data informs rota adjustments" and "Stock levels are used to plan reorders" are row 63. "Checkpoint logs are linked to follow-up actions" is row 95.
  - In my per-row trace, the cues `inform`, `used for` and `to minimise` fire only on held-out rows. `linked to` and `compiled <freq>` fire on no row's claim text.
  - Of the 3 new held-out catches (61, 63, 92), two (61, 63) come from cues named on those very rows. The third (92) comes from the bug in issue 3.
  - So the clean out-of-sample gain from this change is roughly zero, not +3/17. A freeze decision based on "41% held-out" would be misinformed.
- **Fix:** in the report and the EVAL.md amendment, state that rows 51-100 informed the cue list through T-240, so the split is not a clean held-out. Report the 16/28 as in-sample. If an honest out-of-sample number is wanted, it must come from an unseen sheet, such as the next scored run.

### 2. The absolute cue falsely flags backed claims when the passage states "all" as a count against a different noun (2 new L3 E2 flags, not reported)
- **Where:** `app/backend/app/tender/claimcheck.py:562` (`_near_positive(toks, _stem(nxt[0]))`) and `_complete_marks` at :523-531.
- **Evidence:** replay_checker E2 on L3 rises from 47 to 49 flags. Both new flags are false:
  - S01-cleaning-civic-offices-conveniences:2.2(a): "All operatives and supervisors receive company, site and health-and-safety induction on joining. [E-8]"
  - S09-grounds-brackenholt-town:2.2: "Induction ... applies to all 102 operatives and 102 of 102 are recorded as complete ... [E-8]"

  E-8's row reads `| Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining |`. The claim is fully backed, but "all" must sit within 10 tokens of "operativ", and the passage never says "operatives" near it.
- **Related problems:**
  - The `"/"` branch of `_complete_marks` (:529) is dead code. `match_tokens` drops "/" (`'102 / 102'` gives `['102','102']`), so "102/102" never counts as "all", although the docstring and report say it does.
  - Tune row 11's "catch" is the same artefact. qa flagged row 11 for the wider training programme (COSHH 76/78), not the induction "all", so the rule fires for the wrong reason, and tune's 9/11 overstates the effect.
  - The test `ABS_POS "all"` ("Induction is delivered to all operatives and supervisors", with a passage that drops "All 102") encodes the false-flag behaviour as correct.
- **Fix:**
  - Treat a positive equivalent or full count in the cited table row or sentence that holds the claim's subject (for example "Induction") as backing, not only one next to the claim's noun.
  - Make the n/n check work on the raw text (regex `\b(\d+)\s*/\s*\1\b` and `\b(\d+)\s+of\s+\1\b`) rather than on `match_tokens`.
  - Add the two L3 sentences above as negative tests.
  - Report the E2 flag delta in T-241-replay.md, as the T-239 report did.

### 3. A number word after "every"/"each" is read as an absolute, not a frequency
- **Where:** `claimcheck.py:550` handles only digit tokens (`[\d£%.,]+`).
- **Evidence:**
  - `added_purpose_missing("Plans are reviewed every six months [E-1].", "Plans are reviewed every 6 months.")` returns `['every six']`, a false flag on a backed claim.
  - "every two weeks" against "fortnightly" also flags.
  - Held-out row 92 is "caught" only by this bug (qa's reason is scope, not frequency). Without it, the held-out figure is 6/17.
- **Fix:** treat number words (one to twelve, a/an, other, few) like digits for every/each, and skip when the next noun after the number is in `_ABS_TIME`. Add negative tests ("every six months", "every two weeks"). Re-run both replays and update the numbers.

### 4. `absolute_missing` is O(matches x span length)
- **Where:**
  - `claimcheck.py:547`: `raw = match_tokens(text[m.end():])[:6]` tokenises the whole remainder for every match.
  - `claimcheck.py:544`: `_ABS_SKIP_BEFORE.search(text[:m.start()])` scans the whole prefix.
- **Evidence:** `"all staff " * n`: n=250 takes 62 ms and n=1000 takes 886 ms (ratio 14.2 per 4x input, quadratic). n=8000 did not finish within 2 minutes. The bar says linear. Real spans are short model sentences, so the practical risk is low, but the fix is one line each.
- **Fix:** tokenise a bounded window (`text[m.end():m.end() + 120]`) and search a bounded tail (`text[max(0, m.start() - 16):m.start()]`). Extend the ratio test to cover `"all staff " * n` at level 2.

## Suggestions (not blocking)

- **False negative in negative absolutes** (`claimcheck.py:568`): `"one"` counts as a negator for never/none/nobody. `added_purpose_missing("We never use agency staff [E-1].", "We use one bank of relief staff.")` returns `[]`. Use "one" only for "no one", and only next to a negator.
- **Digit zero:** "No complaints are outstanding" against "0 complaints outstanding" flags. Accept a digit `0` near the noun as a negator.
- **Report the total flag rate as well as the delta:** under t241, 21/72 (S) and 26/72 (F) qa-supported L2 rows are flagged in total, mostly quote-stand-in noise that was already in base. The report says "caught counts include rule 2/3 noise", which is honest, but readers should see the absolute rate.
- **Fidelity of the `t239` ruleset in `replay_sheet.py`:** it uses level 1 with the *new* stemmer, so it is not exactly the T-239 code. The report notes this for base. Say it for t239 too.
- **Dead check:** `nxt[0] in ("other", "of", ...)` at :558 checks "of", but `_FILL` has already removed it.
- **Leakage hygiene for the next task:** freeze the cue list before anyone looks at the split it will be scored on, and keep the T-240-style escape catalogue to the tune rows.

## Required for PASS

Fix issues 2, 3 and 4, with negative tests for each. Correct the held-out claim in T-241-replay.md and the EVAL.md amendment (issue 1). Re-run replay_sheet (L2/L3) and replay_checker (E4 A6a and false-flag, plus the **E2 flag delta**), then report the corrected numbers.

---

## Re-review of head d71e428 (review fixes)

**Verdict: PASS.**

### What I verified (evidence)

- **Suite:** I ran it on exact head d71e428 in a clean worktree, with Postgres 16 (role studio/studio, per-run fresh database), python3.13 and the Azure env unset, using `cd app/backend && pytest -q -o addopts=""`. Result: **2057 passed, 1 skipped, 0 failed** (406 s). This matches the builder's figures.
- **Scope:** still clean. There is no diff against main under `eval/results/**`, `ledger.jsonl`, `budget.json` or `state/`. There are no prompt or SHA changes and no model calls.
- **replay_sheet** (L2 and L3). All numbers reproduce exactly:
  - L2, S and F variants: A6c 14/28 caught (rows 1-50: 8/11; rows 51-100: 6/17).
  - New qa-supported flags vs t239: 2/72 (rows 62 and 75, the mild added purposes already disclosed).
  - Total qa-supported flags: 20/72 (S) and 26/72 (F). These are now stated in the report.
  - L3: 0/94 new, A6c 6/6.
- **replay_checker on L3, scenario A:** E4 A6a 40/40 and false-flag 10/130 (0.0769). E2 flags 47 on main and 47 on the branch. The flagged-claim set is identical (0 added, 0 removed).

### Required items

1. **Contamination: fixed.** `T-241-replay.md` has an "IMPORTANT: no clean held-out" section. It names T-240 and rows 61, 63 and 95, and labels all L2 figures as in-sample with the out-of-sample gain unknown. The EVAL.md amendment says the same. The two earlier artefact catches (rows 92 and 11) are named.
2. **Row-backed absolutes and the full count: fixed.**
   - Both L3 E2 false flags are gone.
   - `_FULL_COUNT` now works on the raw text, so "102 / 102", "102/102", "n of n" and "100%" count as "all".
   - `_row_backed` accepts an "all" equivalent in a table row or sentence that shares a content word with the claim.
   - Both L3 sentences are now negative tests. A "96%, no full count" case is a positive test.
3. **Number-word frequencies: fixed.**
   - "every six months" against "every 6 months" returns `[]`.
   - "every two weeks" and "each three months" are negative tests.
   - Separately, the earlier "never" hole (a stray "one" counting as a negator) is fixed: `never` against "one bank of relief staff" now returns `['never']`. It is also a test.
4. **Linear scan: fixed.**
   - The scan uses a bounded window of 120 characters after a match and 16 before it.
   - Measured on 1k vs 4k inputs: "all staff"×n grows 4.8x for 4x the input (was 14.2x); a long prefix grows 3.6x; a large evidence passage grows 3.6x.
   - `test_absolute_missing_is_linear` covers the many-matches and long-prefix cases at level 2.

### Suggestions (not blocking; for the next rule task)

- **`_row_backed` and the near-noun window are permissive, so expect false negatives.**
  - Any sentence that holds "all" and shares one content word with the claim backs the absolute. Example: "All staff complete safety training" is backed by "All visitors sign in. Staff complete safety training: 76 of 78.", because the 10-token window crosses the sentence boundary.
  - This is why row 98 is no longer caught. The negative-count check (n of m with n < m in the row) from T-240 is still the right follow-up.
  - Consider limiting the near-noun window to one sentence or table row.
- **Dead and overly broad entries:**
  - In `_complete_marks`, any two equal adjacent digit tokens add "all" once the evidence holds any full count. This is harmless but broad.
  - `a` and `an` in `_NUM_WORDS` are unreachable, because `_FILL` has already removed them.
