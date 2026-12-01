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
