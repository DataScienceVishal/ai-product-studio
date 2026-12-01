# T-257 review: claim-checker follow-ups (multi-cell quotes, codes, direction, S16-S18)

Branch `p/sme-council-tender-drafting/T-257`, head `52291484`, reviewed against `main` (`git diff main...HEAD`).
Reviewer did not open `eval/probes/T-257/` (the sealed set stays blind).

## Verdict: CHANGES

Two new false passes (fail-open regressions against main) in the code-blanking and multi-cell paths, plus a quadratic regex on
passage text. The direction check and S16-S18 are sound. The suite is green.

## Test evidence

Full backend suite on the exact head, `-o addopts="" -q -p no:randomly`:
`4745 passed, 1 skipped, 8 xfailed, 1 warning in 634.13s` (0 failed). The new file `tests/test_tender_claimcheck_t257.py` passes.

The probes below go through `apply_rules` (draft + `[E-1]`, a single cited passage). Main was run from a `git archive` copy of
`main`, the branch from the worktree. All examples are invented.

## Critical issues

### C1. Code blanking hides a missing name at the start of a sentence (fail-open, new)
`app/tender/claimcheck.py:741` and `:755`. `_blank_present_codes` replaces a present code with `" "` before `names_in`.
`names_in` (`:248`) skips a one-word capitalised word that opens a sentence. So a name that was caught only because it was in a
run with the code is now either alone at the start of the sentence, or moved to the start:

| Claim (passage: "The audit QMS-07 was passed in 2025.") | main | branch |
|---|---|---|
| `QMS-07 Halverton audit was passed [E-1].` | name missing | **supported** |
| `Halverton QMS-07 audit was passed [E-1].` | name missing | **supported** |
| `CERT-QMS-0001 Halverton holds the certificate [E-1].` (passage has CERT-QMS-0001) | name missing | **supported** |
| `Halverton CERT-QMS-0001 holds the certificate [E-1].` | name missing | **supported** |

Mid-sentence cases still flag ("We hold Halverton CERT-QMS-0001 cover"). The build note's claim "a person name next to a
present code still flags" only holds mid-sentence. "Acme QMS-07 certificate ..." at the start of a sentence is an ordinary
tender shape.
**Fix:** do not change where the remaining words sit. Either substitute a lowercase placeholder of the same length (this fixes
the "code first" case), or, better, in `names_missing` read the runs on the original span, drop the words of a present code
from each run, and check what is left as a name even if the run started the sentence. The run had a name-like neighbour, so
the sentence-start exemption should not apply. Add the four rows above as tests.

### C2. Two one-word value cells now count as a labelled row quote, and the wrong row wins (fail-open, new)
`app/tender/claimcheck.py:376`: `if joined == frags[0] and (i == 0 or " " in frags[0])`. For a joined run of cells, `" " in
frags[0]` is always true, so the "a one-word value cell is no label" rule is bypassed by any two adjacent value cells. The first
row whose values match is returned, whatever its label is:

Passage: `Scheme | Status | Current\nDisability Confident | Not held | Yes\nLiving Wage | Held | Yes`, quote `Held | Yes`,
claim `We are a Disability Confident employer [E-1].`. Main: "quoted evidence is too short". Branch: **supported**. The row it
picked is Living Wage. The Disability Confident row says "Not held".
**Fix:** accept a run only if it includes a label: `i == 0`, or some cell in the run is itself a content label (two or more
words on its own), which is the single-cell rule applied per cell. Not just a space in the joined text. Add the case above as a
test. When more than one row matches, return None (ambiguous) rather than the first row.

### C3. `_REF_CODE` is quadratic on slash-joined text, and it runs over the whole evidence for every claim and capitalised run
`app/tender/claimcheck.py:733`. The lookbehind `(?<![\w-])` allows a match to start after `/`, so every segment of
`a/a/a/...` is a start, and each one rescans the run (the lookahead plus the greedy group). Measured `_blank_present_codes(s, s)`:
2,000 segments 0.19 s, 8,000 segments 2.6 s, 32,000 segments 45 s ("Ab/" repeated: 4.2 s at 8,000). `have` is rebuilt from the
full joined evidence on every `names_missing` call, and `_uncovered_invented` (`:1278`) calls it once per capitalised run.
Passages are uploaded firm documents (path lists, URL dumps, CSV exports with slashes), so one bad chunk can slow every claim
check that cites it. It is not exponential, but it is a new cost on content users control.
**Fix:** use `(?<![\w/-])` so a match starts only at a token boundary (this makes it linear). Build `have` once per evidence
(cache it, or pass it in). Optionally cap the token length (`{1,40}` per segment).

## Suggestions (non-blocking)

- **S21. The direction check bleeds across clauses and reads "up to" as a rise.** `_directions` (`:403`) splits clauses only on
  `; | \n . ! ?`. New false flags (main passes them):
  "Costs fell and turnover reached £2m" against "turnover rose to £2m"; "Complaints were cut, with 92% satisfaction" against
  "satisfaction rose to 92%"; "We offer up to 20 places, reduced from 30" against "reduced to 20 places". Also split on `,` and on
  "and/while/but/whereas", and drop "up" when it is "up to" with no "from" or "by" nearby (a cap, not a change).
  The direction check is an AND after `_figures_supported`, so it can never remove an existing flag; I confirmed it causes no
  fail-open. True catches: "rose to 1.2%" against "(down to 1.2%)", and "fell to 1.2%, from 4.1%" against "rose from 1.2% to 4.1%".
- **S22. The held-out false flags on "£0.412m of 2025/26 turnover" and "93.1% in 2025/26" come from the year path, not the
  figure path.** Evidence: with the passage "Turnover in 2025/26 was £3.1m. Training spend was £412,000. In 2024/25 it was
  £390,000.", `£0.412m of 2025/26 turnover` and `£412,000 of 2025/26 turnover` both flag, the same way on main and on the branch.
  Without the year, `£0.412m` passes. With a single FY in the passage, it passes. So `_scaled` handles the leading 0 correctly
  (the builder's item 1 finding stands). The flag comes from the year: "2025/26" is not in the quote's sentence or row, and
  `_single_year` refuses because the passage holds two FYs. The table form is the same: `Measure | 2024/25 | 2025/26\nAudit
  score | 94.6% | 93.1%` flags "93.1% in 2025/26", because the year is in the column header, not the quoted row. "Turnover
  increased from £2.97m in 2024 to £3.82m in 2026" against a `Year | 2024 | 2026` header row is the same root cause (it also
  fails on main). Follow-up: tie a header-row year to the column of the quoted figure, and treat "of 2025/26 turnover" (an FY
  qualifying another noun) as a weaker year binding.
- **S23.** `_blank_present_codes` matches across separators: "CERT/QMS/0001" in a claim blanks against "CERT-QMS-0001" in the
  evidence. That is harmless (same tokens), but say so in the docstring.
- **S24.** "CERT-QMS" (a truncated code) passes on both main and the branch, because each part is in the evidence. The build
  note lists "a truncated code still flags". That is true for the name rule, but the claim as a whole passes. Correct the note,
  or record it as a known limit.
- S16 (`_YEAR_RANGE` separator), S17 (`_NUM_DATE` without spaces) and S18 ("a/one..nine hundred per cent") are done as asked.
  The tests are invented and cover each rule. I did not see any rule fitted to the held-out wording.

## What is good

- The direction check is strictly additive (more flags, never fewer), it is scoped to the quote's row or sentence, and years
  are skipped.
- Multi-cell matching stays inside one row (it splits on `||` or a newline), stops once the joined text gets too long, and is
  linear in practice: a 3,000-cell row takes about 1 ms.
- The build note is honest about the replay not being able to measure these shapes.

## Required before PASS

C1, C2 and C3 fixed, with the probe rows above added as regression tests. The full suite must still be green.

---

## Re-review (4154290a)

Code head 676c8c43 (`app/tender/claimcheck.py`, tests in `tests/test_tender_claimcheck_t257b.py`). Main was run from a
`git archive` copy of `origin/main`, the branch from a worktree. I used my own invented probes, not `eval/probes/T-257`.

### Verdict: PASS

C1, C2 and C3 are fixed and have regression tests. Across 1,165 differential probes, the only verdict changes against main
are the expected ones: fewer false flags on code neighbours that are in the evidence, and a stricter (fail-closed) result
when a one-cell quote matches two rows. I found no new fail-open.

### C1 (fixed)
`_blank_present_codes` (`:756`) now returns the capitalised runs that touch a present code (`_CAP_BEFORE`/`_CAP_AFTER`).
`names_missing` (`:797`) checks those runs as names even at the start of a sentence.
- All four rows from round 1 now flag. My own versions with a different name and code ("Brindle QMS-07 audit ...",
  "QMS-07 Brindle audit ...", "Brindle Foods QMS-07 ...", "Audit QMS-07 Brindle ...", "See QMS-07 Brindle ...",
  "QMS-07 And Brindle ...") flag on the branch, the same as on main.
- Grid: 29 lead words x 5 codes (`CERT-QMS-0001`, `QMS/07`, `QMS-07`, `ISO-9001-2015`, `CERT/QMS/0001`) x 4 positions = 580
  `names_missing` calls against a passage holding those codes and "Halverton Ltd". 110 differ from main, and every one is a
  branch pass where main flagged a word the evidence holds or a pointer word (Completed, See, Ref, Reference, Per, Under,
  Certificate, Audit, Our, The, Scheme, Since, Both, Each, Also, Halverton). No name the evidence lacks (Brindle, Acme,
  Brindle-Foods) passes in any position on the branch.
- The builder's risk is confirmed but it is not a regression. "Passed QMS-07 ..." and "Following QMS-07 ..." still flag when
  the evidence lacks the word. Main flags them too ("Passed QMS", "Following QMS").
- Already the same on main (not caused by this branch): "Brindle, QMS-07 audit ...", "Brindle (QMS-07) audit ..." and
  "Brindle's QMS-07 audit ..." pass, because the comma, bracket or possessive breaks the run and the sentence-start rule then
  skips "Brindle". Follow-up below.

### C2 (fixed)
`quote_cell_row` (`:360`) now accepts a run of cells only when it starts the row or one of its cells has two or more words,
and returns None when more than one distinct row matches (`:387`).
- Round-1 case ("Held | Yes" with "Disability Confident | Not held | Yes"): main says too short, branch says too short.
- Differential: 5 invented tables x 13 quotes x 9 claims = 585 `apply_rules` runs. There are 2 differences from main. Both
  are the builder's flagged risk: the single-cell quote "Below target" appears in two rows ("Staff turnover", "Complaints
  closed"). Main used the first row, so "Complaints closed were below target" passed on the Staff turnover row's evidence.
  The branch now says the quote is too short. That is fail-closed and correct: the quote does not say which row it is.
- A two-word value cell ("Held in full | Yes", "Not held | Yes") now counts as a label. Because ambiguous rows return None,
  the row that comes back is the only row holding that text, so it is the right evidence. No fail-open in the grid.

### C3 (fixed; linear on the evidence side)
`(?<![\w/-])` plus `{0,40}`/`{1,40}` segment caps, and `_evidence_codes` is `lru_cache`d. `names_missing` with a short claim
against large evidence, at 8k / 32k / 128k repeats:

| evidence shape | 8k | 32k | 128k |
|---|---|---|---|
| `AB-1 ` | 0.08 s | 0.25 s | 1.07 s |
| `AB/1 ` | 0.05 s | 0.21 s | 1.14 s |
| `x-/` | 0.02 s | 0.05 s | 0.17 s |
| `Ab Cd/` | 0.02 s | 0.10 s | 0.42 s |

`_blank_present_codes(s, s)` with `a/` x 2k/8k/32k: 0.001/0.006/0.023 s (round 1: 0.19/2.6/45 s). `Ab/`: 0.002/0.008/0.033 s.
Each 4x step costs about 4x, so the scan is linear.

### S21, S23, S24 (done)
The `figures_supported` docstring now says the direction test only adds flags. The `_blank_present_codes` docstring now
covers matching across separators and the truncated-code limit.

### New suggestions (non-blocking)
- **S25. `_CAP_BEFORE` is searched over the whole span prefix for each present code (`:771`).** `_CAP_BEFORE.search(s[:m.start()])`
  copies and scans the prefix once per code. With a long run of capitalised words that ends in a lowercase word, each scan is
  itself quadratic, so the total is cubic in the claim span. Adversarial span `"Ab "*n + "x " + "QMS-07 x "*n` with
  n = 50/100/200/400 (0.6/1.2/2.4/4.8 KB): 0.016/0.11/0.85/7.2 s. Main: 0.03 s at 2.4 KB and 0.09 s at 4.8 KB. Realistic
  Title-Case text with codes (a 5.4 KB span) takes 0.21 s on the branch against 0.07 s on main. That is about 2x to 3x, and
  quadratic on both. The input is the model's claim span (one sentence), not uploaded evidence, so it is low risk. It is
  also a one-line fix: search only a bounded window, for example `s[max(0, m.start() - 200):m.start()]`, or scan backwards
  token by token. Add a timing test the way `test_c3_code_scan_is_linear` does.
- **S26 (already on main).** A name glued to a present code by punctuation at the start of a sentence ("Brindle, QMS-07",
  "Brindle (QMS-07)", "Brindle's QMS-07") passes. Treat `'s`, an opening bracket and a comma before a code as adjacent in
  `_CAP_BEFORE`.
- **S27 (already on main).** "We hold Cyber Essentials [E-1]." with the quote "Not held | No" from the row
  `Cyber Essentials | Not held | No` passes on both main and the branch. The polarity check does not see a negating table
  cell. This is worth a board task, because it is a fail-open on a common tender shape.

### Test evidence
- `tests/test_tender_claimcheck_t257.py` + `tests/test_tender_claimcheck_t257b.py`: 65 passed in 17.5 s.
- All 20 `tests/*claimcheck*` files: 2786 passed, 8 xfailed in 556 s.
- Full suite (`pytest tests`, serial, about 25 min) ran to 100%. The output ends in progress dots, with no failure or
  error section, so nothing failed. The project's `addopts = "-q"` plus my `-q` hid the count line. The builder reports
  4768 passed, 1 skipped, 8 xfailed on 676c8c43.
