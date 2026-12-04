# T-334 review: quote row width cap (branch p/sme-council-tender-drafting/T-334, head 82c5add6)

Reviewer: reviewer agent. Diff: `git diff origin/main...82c5add6` (claimcheck.py +11, new test file +31, build/NEXT notes).

## Verdict: PASS

The cap can only add blocks, and on the attack grids it changes no verdict. The 7000-cell case it targets goes from 32 s and exporting to 0.03 s and blocked. The slow paths that are left already exist on main. The T-328 10 s guard bounds them, and they fail closed. They are follow-up suggestions, not blockers for this branch.

## Correctness (bar 1)

- **Placement.** `quote_row_too_wide` is a new `elif` in the `verdict == "supported"` chain of `apply_rules` (claimcheck.py:3735). It sits right after rule 2 (the quote is in the cited passages) and before rule 3 (`negated_by_evidence`) and every per-cell scan. The branch only ever sets `unsupported`/`rule`. Rules 5, 4 and 2 are earlier and unchanged. Only claims that would otherwise have reached the later checks are affected, and those are all checks that can only block. After the chain, the one rewrite is the opinion relabel (`unc_ops`, lines 3801-3878). It applies only to uncovered sentences, never to a cited `unsupported` claim. **The cap cannot make a claim export.**
- **Walrus variable.** `evidence :=` is bound in the rule-3 condition. When the cap fires, that condition is never evaluated. I checked every later use of `evidence` (figures_supported, names_missing, added_purpose_missing, purpose_phrase_missing). All of them are in later `elif` conditions of the same chain, so none is reached after the cap fires. No NameError and no stale value from an earlier loop iteration.
- **Splitting.**
  - Rows: `_ROW_SPLIT` (`\|\s*\||\n+`) is the same splitter that `quote_cell_row` and the row helpers use.
  - Cells: `_CELL_SPLIT` (`[|\t]`) is the same set as the `re.split(r"[|\t]", row)` in `quote_cell_row`, so pipes and tabs both count.
  - Escaped pipes: `\|` is split as a cell boundary here, and everywhere else in the module too (no splitter honours the escape). The cap therefore reads cells the same way as the scans it protects.
- **Boundary (minor).** The cap counts raw split pieces, including the empty pieces before a leading `|` and after a trailing `|`. Measured on the branch:
  - `"| a "*n + "|"` (outer pipes) is flagged from n = 63.
  - `" | ".join(["a"]*n)` (no outer pipes) is flagged from n = 65.
  - The reason text says "more than 64 cells". Both directions over-block, so this is safe, but the message and test should match the real threshold (S2).

## Differential (bar 2)

Branch app vs main app (extracted with `git archive origin/main`), each script run with `python -I <script> <backend dir>`:

| Grid | Rows | Verdict differences |
|---|---|---|
| reviews/T-293e-attack.py | 187 | 0 |
| reviews/T-293d-attack.py | 38 | 0 |
| reviews/T-293d-attack-r1..r10.py | 856 | 0 |
| reviews/T-317c-attack.py | 27 W rows + T timing rows | 0 (the only lines that differ are timings, every T row BLOCK on both) |

- **Invented-row flips (block to export): 0.**
- **Honest-row flips (export to block): 0** across 1100+ rows. No quote in any grid has a row wider than 62 cells.
- **Known limit, by construction.** An honest quote of a 70-column header row (`| Service | W0 | ... | W69 |`) exports on main and blocks on the branch. This is the intended over-block from T-334-build.md. Real tender tables (pricing schedules, KPI tables, a 52-week calendar with a label column) are under the cap. A quote of a full 53+ week row with outer pipes and extra columns could reach it.

## Tests (bar 3)

- `test_7000_cell_rows_block_fast`: meaningful. On main this input takes 32 s and exports, so the test fails on main and passes on the branch. It asserts both the block and the time.
- `test_row_width_cap_boundary`: weak. 60 vs 70 does not pin the real threshold (63 with outer pipes, see Boundary).
- `test_honest_table_claim_still_supported`: a good guard against the cap over-firing on a normal two-row table.
- Full suite: started on this tree (`python -m pytest -q -n 4 -o addopts="" -p no:cacheprovider`, local Postgres 16). At the 18-minute time box it was at about 32% with **0 failures**. The run is slow on this box, so the full result is not available. The builder had also run only `-k claimcheck` and the new file (NEXT-T-334.md item 1). **The full green suite must still be confirmed before merge**, as the merge rule requires.

## Critical issues

None.

## Suggestions (follow-up task, not blocking)

**S1. The quadratic loop in `quote_cell_row` is still reachable on the branch through the passage side.** The loop runs over *passage* row cells and stops only when `joined` reaches `len(frags[0])`. A long quote whose rows are all narrow (so the cap does not fire), cited against a passage with a very wide row, still loops for every start cell. Measured on the branch:
- P1: a 1500-word prose quote and a 6000-cell row elsewhere in the same passage took **12.5 s** (exports, honest-looking claim).
- P2: 400 narrow quote rows and a 6000-cell passage row took **8.8 s**.

On main, the same shape at 2000 cells takes about 1 s, so this is not a regression. The T-328 10 s per-draft guard (`apply_rules_guarded`) bounds it and fails closed. Passages are the tenant's own documents, so the impact is a slower, blocked draft, not a bypass.

Linear fix inside `quote_cell_row`: skip a row whose whole joined text is shorter than `frags[0]`, because no run in it can equal the quote. Also cap passage-row cells the same way, or break the `j` loop once `joined` is longer than the quote (the `>=` break already exists; the missing piece is the whole-row length pre-check). Add P1 and P2 as timing tests.

**S2. Make the threshold and message agree.** Either count non-empty cells (`[c for c in ... if c.strip()]`, like `quote_cell_row`) so that "more than 64 cells" is literally true, or say "about 64". Then pin the boundary in the test at 64 and 65 (both pipe styles) instead of 60 and 70.

**S3. Make test 1 check the reason.** Assert that the T-334 reason is the one that fired, so a future rule that blocks first cannot hide a regression in the cap.

## Evidence files

- Probe used for S1 and the boundary: scratchpad `probe.py`. Its inputs are described above and can be rebuilt from this description.
- Attack outputs: identical JSON or text on both trees, except T-317c timings.

## Re-check 1 (app head 2534767b, fix rounds 1 and 2)

Reviewer: reviewer agent. Diffs read: `git diff d8a8508d 8e341f9d` (round 1) and `git diff 8e341f9d 2534767b` (round 2), app only. Main = origin/main c64a2282 (extracted with `git archive`). Commits after 2534767b (51fdc9e3, 7a11c02f) touch only reviews/T-334-security.md.

### Verdict: CHANGES

S2 is resolved, and the grids are clean. But round 2 adds a new fail-open: an invented credential claim that blocks on main now exports on the branch (R1 below). This branch was meant to only add blocks, so it cannot merge with this flip.

### What was checked

- **S2: resolved.** `_row_cell_count` counts non-empty cells, the same way `quote_cell_row` reads them. The message now says "more than 64 non-empty cells". The boundary is pinned at 64/65 for outer-pipe, inner-pipe and tab rows.
- **Round 1 (8e341f9d): fail-open, confirmed independently.** Skipping passage rows over 64 cells let "We hold Cyber Essentials Plus [E-1]." with quote "Cyber Essentials Plus" export against a 65+ cell row that has an Expired, Lapsed or Pending cell. On main every case blocks. My probe: 0 of 16 export at 64 cells, 14 of 16 export at 65 and 72 cells. Security S-2 found the same thing. Round 2 fixes this case, and my probe gives the same result on the branch as on main (8 exports each, all honest "No" rows).
- **Round 2 timing.** The bounded run loop makes `quote_cell_row` O(cells x 64). Measured in `apply_rules`, branch vs main:
  - P0: a one-cell 30 KB quote against a 7000-cell row took 0.49 s vs 12.8 s.
  - P1: prose against a 6000-cell row took 0.26 s vs 4.6 s.
  - P2: 400 narrow rows against a 6000-cell row took 0.25 s vs 7.3 s.
  - Same verdicts on both trees. S1 from the original review is resolved.

### Differential (head 2534767b vs origin/main)

| Grid | Rows | Verdict differences |
|---|---|---|
| reviews/T-293e-attack.py | 187 | 0 |
| reviews/T-293d-attack.py + r1..r10 | 894 | 0 |
| reviews/T-317c-attack.py | 27 W rows | 0. The only differing lines are the T timing rows, and every T row is BLOCK on both trees. |

- Invented flips to export: **0**.
- Honest flips to block: **0**.
- I also ran the same grids on 8e341f9d: 0 differences there as well. The grids have no row over 64 cells, which is why they missed S-2 and R1.

### Tests

- `-k claimcheck` on 2534767b: **7125 passed, 46 xfailed, 2208 deselected, 0 failed** (830 s).
- `tests/test_tender_claimcheck_t334.py`: 5 passed.
- I did not run the full suite. The coordinator is running it.

### Critical issues

**R1. A prose quote that spans more than 64 cells of a wide row now exports past a negating cell** (claimcheck.py:588, `for j in range(i, min(len(cells), i + _QUOTE_ROW_CELL_CAP))`).

How it fails:
1. The passage row is `| Cyber Essentials Plus | Expired | note0 | ... | noteN |`.
2. The quote is the same cells joined with spaces and no pipes. `quote_in_any` accepts it.
3. `quote_row_too_wide` sees one cell and does not fire.
4. The run loop stops at 64 cells, so `quote_cell_row` returns None.
5. `negating_cell` (line 1939) then reads only the quote, which is a single cell. It finds no negation and the claim exports.

Measured with the claim "We hold Cyber Essentials Plus certification [E-1].":

| Row width | Branch | Main |
|---|---|---|
| 62 | BLOCK | BLOCK |
| 65 | EXPORT | BLOCK |
| 72 | EXPORT | BLOCK |
| 122 | EXPORT | BLOCK |

The same quote with pipes is blocked by the T-334 rule.

- **Likelihood:** low. The model would have to quote 65+ cells of one row as prose.
- **Why it still blocks the merge:** it is an invented block-to-export flip, and the cap's design rule (T-334-build.md, first review) is that it can only add blocks.

**Fix (fail closed):** in `quote_cell_row`, if a run reaches the cap while `frags[0]` still starts with `joined` (the run was still matching), return a "too wide" signal. Then have `apply_rules` block with the T-334 reason; a sentinel return or a separate `quote_run_too_wide(quote, passages)` check before rule 3 would both work. Do not return the row instead: using the row as evidence loosens the length test (rule at line 3757). Add the 65/72-cell prose-quote Expired case as a must-block test, plus a 64-cell prose quote that should still block through `negating_cell`.

### Suggestions

- **R2.** Round 2 deleted `test_honest_table_claim_still_supported`, the only honest-export guard in the T-334 file. Restore it (it was not superseded).
- **R3.** In `test_one_cell_quote_against_wide_passage_row_is_fast`, `blocked` is unused. Assert what the verdict should be, or drop the variable.
- **R4.** Add one wide-row (65+ cells) case to an attack grid so the differential covers the regime these fixes touch.

Evidence: probe scripts `neg.py` and `edge.py` in the reviewer scratchpad. Their inputs are fully described above.

## Re-check 2 (app head 63548de4, fix round 3)

Reviewer: reviewer agent. Diff read: `git diff 2534767b 63548de4 -- app`. Main = origin/main e336ee86. Its app tree is identical to c64a2282, which I extracted with `git archive`. Commits after 63548de4 (50ecc69b, 9556b844) touch only reviews/T-334-security.md.

### Verdict: PASS

R1 is fixed and fails closed. R2 and R3 are done. Every invented-claim variant I tried blocks on the branch. The grid differential has 0 flips. `-k claimcheck` is green.

### R1: fixed

How the fix works:
- `_quote_cell_rows` returns `(rows, capped)`. `capped` is set when a run reaches its 64th cell while `frags[0]` still starts with the joined text.
- `apply_rules` blocks with the T-334 reason when `quote_row_too_wide(quote) or quote_run_capped(quote, cited)`.
- `quote_cell_row` returns the same values as before, so the length test (line 3757) is not loosened.
- The cap check comes after the `len(joined) >= len(frags[0])` break. A quote that exactly fills 64 cells is therefore still a hit and is not capped. The probe confirms this: honest 64-cell rows export.
- `startswith` on token text can over-match where one cell is a prefix of another, for example "note1" and "note10". That only adds blocks.

Probe results, with the claim "We hold Cyber Essentials Plus certification [E-1]." and a row of Cyber Essentials Plus | Expired | noteN... at 63, 64, 65, 72 and 122 non-empty cells. Variants:
- prose quote against an outer-pipe row
- prose quote against a tab row
- prose quote against an inner-pipe row
- a quote with pipes in some places and spaces in others
- the row placed after a header row
- the Expired cell placed last, with the quote starting at a multi-word label in the middle of the row

| Width | Branch (head 63548de4) | Main |
|---|---|---|
| 63 and 64 | all 6 variants BLOCK, negating-cell reason | same |
| 65, 72 and 122 | all 6 variants BLOCK, T-334 "too wide" reason | all BLOCK, negating-cell reason |

**Invented flips: 0.** The R1 cases that exported at 2534767b are now blocked.

### Honest wide-row quotes

| Case | Branch | Main |
|---|---|---|
| Quote of 2 cells ("Cyber Essentials Plus \| Held") from a 65/72/122-cell Held row | EXPORT | EXPORT |
| Short honest prose from a tab-separated passage | EXPORT | EXPORT |
| Prose quote of a whole 65+ cell Held row | BLOCK | EXPORT |
| A 64+ word honest prose quote of a tab-separated-word passage | BLOCK | EXPORT |

The two cases that newly block are the intended over-block for 64+ cells. The reason tells the writer to quote fewer cells, so this is fail-closed and the claim can be fixed. A 3000-word tab-separated quote now blocks in 0.05 s; on main it took 1.8 s and exported.

### Differential (head 63548de4 vs main)

| Grid | Rows | Verdict differences |
|---|---|---|
| reviews/T-293e-attack.py | 187 | 0 |
| reviews/T-293d-attack.py + r1..r10 | 894 | 0 |
| reviews/T-317c-attack.py | 27 W rows | 0. W rows identical; the 6 T timing rows are BLOCK on both trees. |

Invented flips to export: **0**. Honest flips to block: **0**.

### Tests

- `-k claimcheck` on 63548de4: **7128 passed, 46 xfailed, 2208 deselected, 0 failed** (831 s). That is 3 more than re-check 1, from the restored and new T-334 tests.
- I did not run the full suite. The coordinator is running it, and the merge still needs it green.
- The new tests are meaningful. `test_prose_quote_of_wide_row_blocks` fails at 2534767b. `test_honest_wide_row_cell_quote_not_capped` guards the over-block side. `test_honest_table_claim_still_supported` is back.

### Suggestions (follow-up, not blocking)

- **R4 (still open).** Add a 65+ cell row, both invented and honest, to an attack grid so future differentials cover this regime.
- **R5.** `apply_rules` now scans the cited rows three times per claim (`quote_run_capped`, then `quote_cell_row` in `negating_cell`, then again for the length test). Each scan is O(cells x 64), so this is fine. Caching `_quote_cell_rows` per claim would make it one scan.
- **R6.** The `_quote_cell_rows` docstring still says "that row; else None". Update it to describe the `(rows, capped)` return.
