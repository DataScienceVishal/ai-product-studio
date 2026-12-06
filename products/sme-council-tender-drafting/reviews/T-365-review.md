# T-365 review: block-only `Label: value` pair reader

Reviewer gate. Branch `p/sme-council-tender-drafting/T-365` at `001a345e`, compared with `origin/main` at `7cb5ce47` (git worktree in reviewer scratch). Sealed rows are referred to by id only; no sealed text appears here.

## Verdict: CHANGES

The reader does what the diagnosis asked: T361-073, -086 and -087 now block raw and flat, no invented row flips to export, and the module cannot export anything. But it adds **3 honest false blocks on the sealed set (T361-052, -053, -054, flat)** and **2 more on fresh honest variants**, all from one mechanism: heading words, typically the company's own name, get absorbed into the first label of a flat run. The claim names the company, so the first pair "matches better" than the pair that really holds the figure. Financial summaries, insurance schedules and contract sheets headed with the company or council name are the most common tender evidence, and the app path is the flat path (diagnosis section 1). So this is at least Medium. Under the gate rule, that means CHANGES.

## 1. Correctness and block-only

- `claimcheck.py:1051-1055`: the hook only does `return False` (block) when `labelpairs.unbacked(...)` is True. Otherwise it falls through to the existing rules unchanged. `labelpairs.py` only returns booleans to that hook and has no other caller. **No new export path.** Confirmed by reading the code, and by sealed and fresh measurement: 0 block->export flips anywhere (below).
- Exceptions: 20,000 random fuzz inputs (colons, digits, `£`, `%`, FY tokens, newlines, `|;,.`) raised nothing. `max(...)` in `_figure_blocked:244` always has the holder itself in its generator, so it cannot be empty.
- Pool: `_lp_pool` = flat pool plus line-keeping `_tpool` texts, deduplicated. The "every occurrence is a pair value" check (`_figure_blocked:213-220`) is applied to every text, so a figure written in prose in any form backs the claim. That is correct and conservative.

## 2. Sealed measurement (measurer run; CSVs in reviewer scratch, baseline files untouched)

T-361 (`eval/probes/T-361/run_attack.py`):

| | INV raw block | INV flat block | HON raw block | HON flat block | errors |
|---|---|---|---|---|---|
| main `7cb5ce47` | 23/49 | 16/49 | 10/38 | 10/38 | 0 |
| branch `001a345e` | 25/49 | 22/49 | 10/38 | **13/38** | 0 |

Per-id changes, branch vs main:
- Required ids: **T361-073, -086, -087 now block raw and flat** (raw was already block; flat export->block).
- Other invented gains: T361-007 (raw+flat), T361-060 (raw+flat), T361-056 (flat).
- **Invented block->export flips: 0.**
- **Honest export->block flips: T361-052, T361-053, T361-054 (flat only).**

T-346 (`eval/probes/T-346/run_attack.py`): identical on branch and main. INV 94/94 block, HON 39 block / 22 export, errors 0, **0 per-id changes**.

Mechanism of the 3 honest flips, traced with `labelpairs.unbacked` on the flat passage. All three share one passage shape: a financial summary laid out as per-year blocks of 2 labels each, under a heading line that holds a comma and the company name, with a claim that names the company.
- Removing the company words from the claim makes all three stop blocking.
- Replacing the heading comma with a full stop does NOT help: the first pair's strict reading still holds 5 words.

## 3. Fresh adversarial variants (my own, 16 INV and 24 HON, raw and flat, branch vs main)

Covered: times `08:00`/`10:30`/`14:00`, ratio `3:1` (as a value and as the claim), `Note:` lines before and inside a run, a URL label, `Founded: 2009`, heading-word and company-name first labels, multi-line prose with colons, insurance labels, FY labels, units ("hours"), repeated label first words ("Net margin"/"Net profit"), and year-block layouts.

| group | main | branch |
|---|---|---|
| INV (16) block raw / flat | 13 / 8 | 15 / 15 |
| HON (24) export raw / flat | 22 / 22 | 22 / **20** |

- New INV blocks (export->block): R-I02, I03, I04, I12, I13 (flat), and R-I05, I11 (raw and flat). **0 block->export flips.**
- Remaining INV leak, same on main and branch: R-I15, a year-block layout with "Staff: N" under each year heading and the wrong year claimed. Not this task's scope.
- **New honest false blocks (flat only):**
  - R-H09: passage `Insurance cover, <Company> Ltd / Public liability: £5m / Employers' liability: £10m`, claim "<Company> holds employers' liability cover of £10m."
  - R-H22: passage `Grounds maintenance contract, <Council> / Value: £185k a year / Term: 3 years / Sites: 42`, claim "Our <Council> grounds maintenance contract covers 42 sites."
  - Same mechanism as the sealed flips.
- Honest guard rails that stay export: times (R-H01, H02, H16), ratio (R-H03), `Note:` inside a run (R-H14), prose with colons (R-H10, H15), FY year blocks without a company name in the claim (R-H18), company heading with no comma (R-H06, H07, H19), "Net margin"/"Net profit" (R-H17), and insurance without a named heading (R-H08, H21).
- R-H04 (a `Note:` line holding a figure) and R-H05 ("Founded in 2009, we employ 52 people") block on main too. They are pre-existing, not regressions.

## 4. Linear time

On `labelpairs.unbacked` alone, plus full `apply_rules`:
- 5,000-space gaps (10 KB): 0.001 s (0.02 s full).
- 64 KB inputs: pair soup 0.014 s, colon spam 0.014 s, year run 0.025 s, prose 0.000 s. Full `apply_rules` is at most 0.2 s.
- `read()` is linear: `start` only moves forward, and each gap is scanned once.
- **Not linear in claim figures x evidence:** `_figure_blocked:216` rescans every text with `_FIG.finditer` for each claim figure. A 4,000-character claim with about 570 distinct figures against 3 x 64 KB pool texts took **10.6 s**, and the hook calls `unbacked` twice (as written and folded). Realistic claims are far smaller, so this is Low, but the fix is cheap (follow-up F1).

## 5. Tests

`pytest -o addopts="" -n 4 tests/test_tender_labelpairs_t365.py tests/test_tender_claimcheck*.py` (65 claimcheck files) on the branch: **10150 passed, 30 skipped, 31 xfailed, 0 failed** in 251 s. That is consistent with the builder's full-suite result (12772 passed, 31 xfailed including the strict H11 xfail). I did not rerun the full suite. The new tests check behaviour (36 diagnosis twins plus 16 own twins in 4 forms, guards, and timing). There is no twin with a named company or council heading, which is exactly the gap found.

## Required changes

1. **First label of a flat run must not absorb heading words** (`labelpairs.py:118-138`).
   - Today, when the first gap holds any boundary (`,` or a sentence end), `bounded=True` and the named-pair reading `p_words` takes up to 6 words. In flat text those words are the heading ("<Company> Ltd FY2023 Turnover").
   - Fix: for the first pair of a run, use the strict reading (`q` = last word, `p` = last 2 words) unless the boundary right before the label is a line break, `|` or `;`. In the flattened app path that means always strict.
   - Belt and braces: drop from the claim stems (`cw`) any stem that also occurs in the run's text before its first label (the heading). A company or council name in a heading must never count as a label match.
2. **Repeated-label misread as a unit** (`labelpairs.py:91-98`).
   - The "same first word in two gaps is a unit" rule also fires on repeated labels. In year-block layouts "Net profit" repeats, so "Net" is dropped and the holder is read as "profit" only, which weakens its own match (a contributor to T361-053).
   - Fix: treat the repeated first word as a unit only when the words after it differ between those gaps ("hours Urgent ..." vs "hours Routine ..."), not when the whole label repeats.
3. **Add generic regression twins** (new wording, not sealed text) that must export raw and flat in all 4 forms:
   - a year-block financial summary under a "<summary>, <Company> Ltd" heading with claims naming the company (turnover and net profit, middle and last year, one with an "unaudited" qualifier);
   - R-H09-like insurance with a company heading;
   - R-H22-like contract sheet with a council heading.
   Keep invented counterparts (wrong year, wrong label, company named) that must still block.
4. **Re-measure:** sealed T-361 must show T361-052/053/054 back to export flat, T361-073/086/087 still block raw and flat, and 0 invented flips. T-346 must stay unchanged.

## Follow-ups (Low, not blocking)

- F1. Build a per-text index of figure keys to offsets once in `unbacked` (`key -> starts`), so `_figure_blocked` is O(text + claim figures) instead of O(text x claim figures). Measured 10.6 s on a pathological 4,000-character claim. Cheap to do in the same pass.
- F2. Year-block layouts (a year heading line, then labels) are not bound to their year: R-I15 leaks on main and branch. A candidate for a later task that extends the reader with "year heading -> following pairs".
- F3. Pre-existing honest false blocks on main: R-H04 (a `Note:` line holding a figure before a run) and R-H05 ("Founded in 2009, we employ N people").
- F4. H11 strict xfail stays (`_near_words` drops the unit word). As the builder notes, it is pre-existing.

## Re-check 1 (round 2, head `a0206eee`): PASS

What round 2 changed (`labelpairs.py`):
- In flat text, the first label of a run is "bounded" only by a line break, `|` or `;`.
- Heading words in front of the first label are stored on that pair, and their stems are dropped from the claim stems unless a label of the run uses them too.
- A repeated first word counts as a unit only when the words after it differ in every gap that starts with it.

The code reads correctly, and it is still block-only: the hook is unchanged.

**Sealed T-361**, branch vs main `7cb5ce47` (CSVs in reviewer scratch, baseline files untouched):

| | INV raw block | INV flat block | HON raw block | HON flat block | errors |
|---|---|---|---|---|---|
| main | 23/49 | 16/49 | 10/38 | 10/38 | 0 |
| branch | 25/49 | 21/49 | 10/38 | 10/38 | 0 |

- T361-073, -086 and -087 block raw and flat.
- Other invented gains: T361-007 and T361-060 (raw and flat).
- T361-056 flat is no longer gained; it exports as on main.
- **Invented block->export flips: 0. Honest flips: 0** (T361-052/053/054 are back to export).

**T-346:** identical to main (INV 94/94 block, HON 39/22), 0 per-id changes.

**Fresh variants** (my 40 earlier, plus 6 new honest and 3 new invented with company or council headings and colon prose):
- The 6 new honest rows mix: a comma heading with year blocks; a sentence heading naming the company over an insurance schedule; a council name before a comma; "About us:" prose; "Contact:" prose; and "<Company> Ltd: key facts".
- All honest rows export raw and flat, except R-H04 and R-H05, which also block on main (pre-existing, F3). R-H09 and R-H22 are fixed.
- 0 invented block->export flips. New invented blocks vs main: R-I02, I03, I04, I05, I11, I12, I13 and R2-I01. R2-I02 and R2-I03 block on both. R-I15 still leaks on both (F2).

**Linear time** (`unbacked` alone):
- 5,000 spaces: 0.001 s.
- 64 KB pair soup: 0.012 s. 64 KB year run: 0.022 s. 64 KB colon spam: 0.018 s.
- 64 KB heading followed by a run: 0.018 s.

F1 (rescanning the evidence once per claim figure, 10.6 s on a pathological 4,000-character claim) is unchanged and stays a Low follow-up.

**Tests:** `tests/test_tender_labelpairs_t365.py` gives 246 passed, 1 xfailed (strict H11). The builder reports the full suite at 12808 passed, 0 failed.

**Verdict: PASS.** Follow-ups F1 to F4 above remain open and are Low.
