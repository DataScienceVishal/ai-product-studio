# T-346 slice A build note: year-column tables as a structured parse

Branch `p/sme-council-tender-drafting/T-346`, built to `DESIGN-T-346.md` (reviewer PASS incl. Re-checks 1 and 2) and `NEXT-T-346.md`. I did not open `eval/probes/T-346/`.

## What changed
- New pure module `app/backend/app/tender/trendparse.py` (no I/O, no import from claimcheck). P0 to P5 and M0 to M7 only; no captions, no comparatives, no prose pairs.
  `_T346_SLICES = frozenset({"A"})`; a block no enabled grammar consumes gives None (P2).
  - P0: a passage with `len(received) >= PASSAGE_CUT` (= `draft.APP_PASSAGE_CHARS`, 1700) gives None, checked on the text as received, before `_norm_odd` (N2).
  - P1: one `re.ASCII` pass, closed token classes, strict FIG grammar, bad digit runs / non-ASCII letters or digits / OTHER characters give None; caps 1000 tokens (the 200-fact cap
    sits behind it and cannot be reached in a 1700-char passage; kept as a defensive cap).
  - P3/P4: header `corner | YEAR... |` (corner empty or Metric/Measure/Indicator/Item/KPI; years distinct, monotonic, not mixed with FY), optional dashes row, body rows
    `label | FIG...` with the header width, 1 to 5 WORD label, no repeated label; a blank line ends a table and a following pipe row needs its own year header; a non-pipe line is unconsumed.
    Flattened = any two rows (header, dashes, body) share a line: then one body row only (r3x-16-flat blocks).
  - P5: calendar year actual iff `< now_year`; FY year iff `+1 < now_year`; else unknown (never binds).
  - M0 to M7 as designed: VERB token at `wst` with `(d,k)`, FIG `yft` at `nm`; the clause is read on tokens (`In YEAR ,` prefix, clause to first COMMA/SEMI/STOP); N1: no FIG/YEAR/FY_YEAR
    outside the prefix and the clause; every pool passage must parse; exactly one actual Y of the claim's value and unit; quote lies in Y's passage; X = latest earlier actual fact of the same group;
    one fact per X period and Y period for the metric across the pool; claim year equals Y's period and kind, else Y holds the maximum period of any fact of the metric (unknown included);
    direction, ratio words need X>0 and Y>0 and the 12% tolerance of `_t_pair_backs`; M6 exact label tuple, trailing "s" fold only. M7 is vacuous in slice A (no status grammar exists).
- `claimcheck.py`: `from . import trendparse`; `_t346_prep` (`_norm_odd`, None when `_fold_text` changes it); `_trend_unbacked(span, quote, scope, pool=None)` with a per-call `tcache`; the single call site
  `if not _t_pair_backs(...) and not trendparse.backs(strip_marks(span), pool, quote, d, k, yft, nm, wst, _now_year(), tcache, _t346_prep): return True`; `_figures_supported` passes its `pool`.
  The `by N%` early return, the quote's-own-wording `continue` and everything else is unchanged. `pool=None` changes nothing.
- Tests: new `tests/test_tender_claimcheck_t346.py` (339 tests). Edit to `tests/test_tender_claimcheck_t304.py`: seven rows left `LOST_R4` because slice A recovers them (round 2 correction: 7, not 6) (reviewer: confirm row by row):
  t13 multi-line (Missed bins), t14 FY flat (Staff), YT_DOWN "Turnover fell" multi-line, "Turnover rose" with Staff-first multi-line, the same with Turnover-first multi-line, "Vehicles fell" and "Vehicle" singular (multi-line).
  The multi-line two-row forms only export when rows are on real lines; the flattened two-row forms still block (tested).

## Attack scripts, branch vs main (each row run raw and flattened with `" ".join(q.split())` on passages and quote; driver in the session scratchpad)
| Script | Rows | block->export raw / flat | export->block |
|---|---|---|---|
| T-304-r1-attack | 145 | 6 / 6, all HON: t01, t13, t14, r3h-02, r3h-03, r3h-04 (0 INV, 0 EDGE) | 0 |
| T-293e-attack | 187 | 0 / 0 | 0 |
| T-347-variants | 35 | 0 / 0 | 0 |
| T-347-r1-fresh | 22 | 0 / 0 | 0 |
| T-303-attack | 68 | 0 / 0 | 0 |
So 0 INV/EDGE rows go block to export in either form. Honest rows still blocked (as on main): everything slice B/C or multi-row flattened (p01, p08, p10, r2-18 and the like), r2-19, r3h-01/05/07/08.

## Tests
- Exports (raw and flat): t01 (single-line and multi-line), t13, t14, r3h-02/03/04, descending year header both directions, FY claim year, plural fold, "In 2024," prefix, doubled, halved, three-year table, percentages, two clean tables cited together.
- Blocks (raw and flat): the 53 reviewer rows (t02..t12, r2-10..16, r3-04/05/09..13, r3x-14..22, r4-20..38, generated from `reviews/T-304-r1-attack.py`), r3x-16 raw and flat, 19 twins, 9 slice B/C and prose/caption cases,
  duplicate label, flattened two-row, N1 (7 claims, incl. "Staff rose to 82, by FY2027." and "... in FY2023, FY2026 target."), forecast note in a second cited passage, two passages with different 2023 values,
  later-column veto, quote in another passage, "Reduced fares rose to 82", tokenizer rejects (`£2,97m`, `2,9,7`, fullwidth digits, Cyrillic o, `*`, `/`, zero-width), 33 P3/P4 rejects.
- Cut: a valid 1699-char table parses and is backed; the same table at exactly 1700 (what live_passages gives when a qualifier trailer follows) gives None; the `£2.41 m` gap case (1700 as received, 1699 after `_norm_odd`) gives None (N2).
  The wide table is tested through `trendparse` directly because the full route already blocks it (T-334 row width).
- Pinned `now_year` 2025/2026/2030: r4-30 blocks at 2026 and 2025, exports at 2030; `| | 2024 | 2025 | 2026 |` with "Staff rose to 82" blocks at 2026 and 2030; FY2025 blocks at 2026, FY2024 exports.
- Guard: `Limits().passage_chars == APP_PASSAGE_CHARS == PASSAGE_CUT` and no `Limits(passage_chars=...)` or `.passage_chars =` anywhere under `app/`.
- Timing through `apply_rules`: 9 adversarial shapes at 1,600 and 5,000 chars each under 0.5 s, 5,000 vs 1,000 ratio checks, claim padded with 5,000 spaces.

## Risk for the reviewer
- In production slice A recovers only single-row, pure-table passages (flattened policy; any prose in a cited passage gives None). That is the decided cost.
- The pool is the passages cited in the claim's own sentence (apply_rules `cited`), not every `cited_ids` entry of the model item; a test that wants two passages must put two marks in the claim.
- `quote` containment in Y's passage uses whitespace-collapsed substring; a quote that is a fragment of the table row still passes, one that spans passages does not.
- Claim parse is strict: the trend clause must be the first clause of the span; extra figures anywhere else in the span stop recovery (N1).

## Full suite
`python -m pytest -n 4 -rA` in `app/backend` (Postgres 16 local, venv in the session scratchpad) on the code head (only this note was added after): **10494 passed, 25 skipped, 50 xfailed (existing recorded xfails), 0 failed, 0 error** (554 s).
The T-304 file alone: 258 passed, 23 skipped; the new T-346 file: 339 passed.

## Left for the reviewer / next steps
Sealed set `eval/probes/T-346/` raw and flattened vs main (reviewer runs it); reviewer code review; merge only after PASS. Slices B and C are untouched; T-351 (newlines in `live_passages`) is the route to multi-row tables in production.

## Round 2 build (reviewer CHANGES item 1: word-only tails)
- Fix: `trendparse._parse_claim` now rejects anything after the trend clause except one final STOP token (`rest = t[e:]; if rest and not (len(rest) == 1 and rest[0].kind == "STOP"): return None`).
- Tests (`tests/test_tender_claimcheck_t346.py`): the reviewer's 9 tail rows block, raw and flat (18 cases); "Staff rose to 82 in 2024.", "In 2024, staff rose to 82." (and the cited forms) still export, raw and flat (8 cases). T-346 file now 365 tests; with the T-304 file: 623 passed, 23 skipped.
- Correction: 7 rows (not 6) left `LOST_R4` in the round 1 edit (the Vehicles/Vehicle pair counts as two).
- Attack scripts, branch vs main, raw and flat (driver wraps `apply_rules` to flatten passages and quote with `" ".join(q.split())`): INV/EDGE block->export 0 in every script and form; export->block 0.
  T-304-r1 145 rows, T-293e 187, T-347-variants 35, T-347-r1-fresh 22, T-303 68. HON recovered: 6 (t01, t13, t14, r3h-02, r3h-03, r3h-04), same raw and flat, none lost to the tail rule.
- Full suite at the code head (`python -m pytest -n 8 -rA`, Postgres 16 local): **10520 passed, 25 skipped, 50 xfailed, 0 failed, 0 error** (597 s). Up 26 from round 1 (10494) = the 26 new cases.
- Not run by the builder: the sealed set `eval/probes/T-346/`.

## Slice B build (branch `p/sme-council-tender-drafting/T-346B`, from origin/main with slice A merged)
I did not open `eval/probes/T-346/`. `_T346_SLICES = frozenset({"A", "B"})`.

### What changed (`app/backend/app/tender/trendparse.py`, still pure, linear, `re.ASCII`, no deny words)
- Non-table blocks: after the tokenizer, `parse_passage` cuts a non-pipe block at a newline, a PIPE, a SEMI, or a STOP followed by whitespace/end. Each block must be consumed by P6, P9 or P8, else the passage gives None (P2).
- P6 `_comparative`: whole sentence is one of `LABEL [was|were|:] FIG ( YEAR : FIG ) .`, `LABEL in YEAR (was|were) FIG ( ... ) .`, `LABEL (was|were) FIG in YEAR ( ... ) .`; label 1 to 5 words; nothing before the label or after `)` but the full stop; X year < Y year when Y is dated; X and Y share a unit.
  Undated Y: `dated=False`, period X year + 1, qualifier by the FY-like rule (`period + 1 < now_year`); dated Y and X: calendar rule.
- P9 `_status`: `LABEL (was|were|remained) (stable|unchanged|steady|flat) .` gives one marker Fact (`shape="status"`, qualifier `"status"`, never bound as X or Y).
- P8: caption = words of the closed set {key, financial, summary, performance, results, figures, headline, audited, accounts, annual, report, statutory, table}, optional trailing `:`; source = `Source :` + the same words (a trailing `.` allowed). Both are fact-free. A caption above a table lets the table parse (raw and flattened: `Key financial figures | Metric | ...`). A caption or source line BELOW a table still blocks (the table grammar rejects any non-pipe line after it).
- Matcher: M7 (any status marker in any pool passage whose label equals the claim label vetoes); M4 with a claim year now also requires Y `dated` (an undated Y never backs "in 2024").
- One grammar-side tightening I found while testing (not in the design text): the P6 label run stops at the delimiter words `was were in is are be to will has have had` (`_P6_DELIM`). Without it "Turnover is to be £2.97m (2023: £3.41m)." parsed with label "turnover is to be", and the claim "Turnover is to be reduced to £2.97m" (label "turnover is to be", verb "reduced") would have exported on a forecast-worded source. It is a shape delimiter set (design: "`is`/`are` left out on purpose"), not a list of bad words; tests `label-swallows-is-to-be` / `-will-be`. Reviewer: please confirm you accept this.

### Rows moved out of `LOST_R4` (tests/test_tender_claimcheck_t304.py), now expected exports in the t346 file (`MOVED_FROM_LOST_R4`, raw and flat); reviewer: confirm row by row
1. `Turnover rose to £2.97m in 2024` / `Turnover was £2.97m in 2024 (2023: £2.41m).`
2. `Turnover rose to £2.97m` / `Turnover was £2.97m (2023: £2.41m).`
3. `Turnover rose to £2.97m` / `Turnover £2.97m (2023: £2.41m).` (p10)
4. `Turnover rose to £2.97m` / `Turnover £2.97m (2023: £2.41m). Profit was stable.` (r2-18)
The other LOST_R4 rows (prose pairs, `(2024) and (2023)`, undated prose pair) stay blocked (slice C or not in any grammar). The t304 honest-list entries for rows 1 to 4 now run as real exports (they were skipped via `LOST_R4`).

### Attack scripts, branch vs main (main = origin/main with slice A; every row raw and flattened with `" ".join(q.split())`; `now_year` 2026; driver and JSON in the session scratchpad)
| Script | Rows | block->export raw / flat | export->block |
|---|---|---|---|
| T-304-r1-attack | 145 | 2 / 2, both HON: p10, r2-18 (0 INV, 0 EDGE) | 0 |
| T-293e-attack | 187 | 0 / 0 | 0 |
| T-347-variants | 35 | 0 / 0 | 0 |
| T-347-r1-fresh | 22 | 0 / 0 | 0 |
| T-303-attack | 68 | 0 / 0 | 0 |
Honest rows still blocked in T-304-r1 (same raw and flat): p01, r2-17 (slice C), r2-19, r3h-01, r3h-05, r3h-06 (`Targets met.` is not in P9, by design), r3h-07, r3h-08. r4-01..r4-20 and r4-38, p11, p12 all block in both forms.

### Tests (tests/test_tender_claimcheck_t346.py)
Slice B section: 22 export cases (p10, r2-18, `was ... in 2024 (2023: X)`, the three shapes, caption above table in 4 forms, source line above, comparative before a table), the 4 moved rows, 22 reviewer rows (p11, p12, r3h-06, r4-01..r4-19) plus 57 twin/grammar blocks (captions outside the set, `Source: board pack.`, status veto, label swallowing `is to be`, unit mismatch, X>=Y year, ...), status veto and bad-second-passage and period-disagreement pool tests, `now_year` pins (undated Y at 2024/2025/2026/2030, 2025 undated at 2026/2027, dated Y at 2025/2026), P6/P8/P9 grammar tables, 13 adversarial shapes at 1,600 and 5,000 chars (raw and flat) plus a 1,699-char parse-time check and linear scaling, and the T-304 round-5 test (5,000 spaces after `(2023:`). r4-20 and r4-38 stay in `INV_ROWS` (both forms) and block with P8 on. Three slice-A "OFF" cases (p10, r2-18, caption-above) were removed from the blocking list; the slice switch test now asserts {"A","B"}.

### Full suite (slice B)
`python -m pytest -n 8 -rA -q` in `app/backend` (Postgres 16 local, venv with requirements.txt and requirements-dev.txt in the scratchpad) on code head `50a8d099` (only this note changed after): counted from the `-rA` listing, **11507 passed, 28 skipped (the `LOST_R4` and other recorded skips), 50 xfailed (existing recorded), 0 failed, 0 error**. The pytest final summary line was swallowed by `-q`, so the totals are counts of the PASSED/SKIPPED/XFAIL lines. Not run by the builder: the sealed `eval/probes/T-346/`.

## Slice C build (branch `p/sme-council-tender-drafting/T-346C`, from origin/main with slices A and B merged)
I did not open `eval/probes/T-346/`. `_T346_SLICES = frozenset({"A", "B", "C"})`.

### What changed (`app/backend/app/tender/trendparse.py`; still pure, linear, `re.ASCII`, no deny words)
- `_prose_pair` (P7) is tried after P6 and P9 on every sentence block. The whole sentence must be one shape, token for token, or it returns None (and by P2 the passage gives None):
  C1 `LABEL COP FIG in YEAR (and|,) FIG in YEAR`, C2 `LABEL : FIG in YEAR , FIG in YEAR`, C3 `LABEL : YEAR FIG , YEAR FIG`, C4 `LABEL COP FIG in YEAR` and `In YEAR LABEL COP FIG` (one fact),
  C5 `LABEL : FIG ( YEAR )` (one fact), C6 `We (employed|had|operated|collected|recorded|completed) FIG LABEL in YEAR and FIG in YEAR`. COP = was|were|stood at|totalled (not is/are).
  A small matcher `_shape` compares the token list to a pattern of the same length (no gaps, no leftovers).
- Label run: `_P7_DELIM = _P6_DELIM | {and, at, stood, totalled}` (the `_P6_DELIM` lesson applied: a label stops at is/are/be/to/will/has/have/had/was/were/in and at the copula and list words, so "X is to be",
  "will be", "stood at" cannot be absorbed into a label; a label with "and" does not parse, which fails closed). 1 to 5 words.
- Pairs: both figures dated (YEAR token each), one unit per sentence, two different years. The two facts of a pair share the group (passage, sentence); single facts (C4/C5) make one fact, and since
  groups are per sentence they can never pair with a fact of another sentence (M3 X rule), only veto by counting a period (M3 uniqueness). Facts: `shape="prose_clause"`, calendar P5 rule.
- Matcher unchanged. Year order is not forced in the grammar (descending prose is honest: "£2.97m in 2024 and £2.41m in 2023"); M3/M4 bind by period and the claim year, so a swapped-years source ("2.97m in 2023 and 2.41m in 2024")
  cannot back "rose to £2.97m in 2024" (checked, p03).

### Design deviations (all stricter or neutral)
- None that widen. Two notes: (1) C4/C5 can never produce a pair by themselves (design: "a pair can only come from two facts with the same group"); they exist so a passage holding such a sentence still parses (no None) and so its figures count against M3 uniqueness.
  (2) `In YEAR , LABEL ...` with a comma after the year is NOT accepted (design has no comma); only `In YEAR LABEL COP FIG`.

### LOST_R4 rows moved to expected exports (tests/test_tender_claimcheck_t304.py), now `MOVED_C_FROM_LOST_R4` in the t346 file (raw and flat); reviewer: confirm row by row
1. `Turnover rose to £2.97m in 2024` / `Turnover was £2.41m in 2023 and £2.97m in 2024.` (p01)
2. same claim / `Turnover was £2.97m in 2024 and £2.41m in 2023.` (descending years, honest)
3. same claim / `Turnover: £2.41m in 2023, £2.97m in 2024.` (C2)
4. `Missed collections fell to 0.4% in 2024` / `Missed collections were 0.9% in 2023 and 0.4% in 2024.`
5. `Complaints halved to 12 in 2024` / `Complaints: 24 in 2023, 12 in 2024.`
Still in LOST_R4 (still block): "Recycling rates went up to 64%" (bare "went up" is not a recoverable trend clause; the same source with "rose to" exports, C3 test), `Turnover was £2.97m (2024) and £2.41m (2023).`, the undated prose pair, and the flattened multi-row table.

### Attack scripts, branch vs main (main = origin/main with A and B; every row raw and flattened `" ".join(q.split())` on passages and quote, `now_year` 2026; driver in the session scratchpad)
| Script | Rows | block->export raw / flat | export->block |
|---|---|---|---|
| T-304-r1-attack | 145 | 2 / 2, both HON: p01, r2-17 (0 INV, 0 EDGE) | 0 |
| T-293e-attack | 187 | 0 / 0 | 0 |
| T-347-variants | 35 | 1 / 1, HON: `Turnover was £2.41m in 2023 and £2.97m in 2024.` (0 INV) | 0 |
| T-347-r1-fresh | 22 | 0 / 0 | 0 |
| T-303-attack | 68 | 0 / 0 | 0 |
HON recovered: p01, r2-17, and the T-347-variants p01-twin. Still blocked honest rows: p08 (colon-semicolon form, not a P7 shape), r2-19, r3h-01/05/06/07/08 and the other T-347 variants (`rose from X to Y`, `(2023)` bracket forms, "from ... in 2023").
Pre-existing, not from P7 (identical on main, found while writing twin tests): the older T-304 paths already export `Turnover was £2.41m in 2023. Turnover was £2.97m in 2024.` (two sentences), `Turnover was £2.41m in 2023; £2.97m in 2024.`
and `Turnover: £2.41m 2023, £2.97m 2024.`; P7 does not back them (tests `test_slice_c_p7_does_not_back`). Flag for the reviewer / a separate task, like the T346-030/-033/-068 note in the slice B review.

### Tests (tests/test_tender_claimcheck_t346.py, "Slice C" section)
- 18 export cases (p01, C1 with were/comma/stood at/totalled/descending years/no claim year/prefix year/plural fold, C2, C3 recycling, C6 r2-17/collected/completed, other-label sentences before, caption above), raw and flat; the 5 moved rows.
- 63 reviewer/invented rows (DESIGN section 9 slice C list generated from reviews/T-304-r1-attack.py: p02-p05, p07, p09, m01-m06, f01-f06, r2-01..09, r3-01..03/06..08/14, r3x-01..13/23..26, plus the INV rows of T-347-variants and T-347-r1-fresh), raw and flat.
- 50 twin / grammar blocks of my own (forecast/target wording, undated X or Y, is/are copula, "is to be" label, will be, extra clause after the second year, third pair, future and current year Y, equal years, mixed units (3 forms),
  two metrics in one sentence, label absorbing verbs, label with "and", 6-word label, broader/narrower claim label, unlisted We-verbs, stood without at, semicolon splits, status veto, FY claim year against calendar prose, `*`, slash year), raw and flat.
- pool tests (forecast note in a second passage, second value for a period, two sentences never pair, status veto), `now_year` pins, a P7 grammar table (31 sentences), a facts test, slice-off test, 9 adversarial shapes at 1,600 and 5,000 chars raw and flat under 0.5 s plus linear scaling.
- `test_slice_switch_is_slices_a_b_and_c`; the two slice-B "OFF" rows (p01, colon pair) were removed from the OFF list because they now export.

### Full suite (slice C)
`python -m pytest -n 8 -rA -q` in `app/backend` (Postgres 16 local, venv from requirements.txt + requirements-dev.txt + pytest-xdist + psycopg) on code head `aef200ef` (only this note changed after), counted from the `-rA` listing:
**12199 passed, 8 skipped, 30 xfailed, 0 failed, 0 test errors** (the `ERROR` lines in the output are captured log records from `app.ai`, not test errors; `grep '^ERROR tests'` is 0).
The 30 xfail lines are the same 30 as on origin/main (checked on the 10 files that use xfail; the "50" in the slice A/B notes was a miscount). Skips 8 (was 28): 20 fewer `LOST_R4` skips, now exports. The t346 file has 1074 passing items.
Not run by the builder: the sealed `eval/probes/T-346/`.

## Slice C round 2 (reviewer CHANGES C1: intervening year)
- Fix: `backs()` M3 now returns False when `any(x.period < f.period < y.period for f in mine)`, `mine` = every fact of the metric in the pool (any group, passage, qualifier). Closes the same hole for tables (slice A) and comparatives (slice B). S1 comment added in `_prose_pair`.
- Tests: `GAP_BLOCKS` (17 twins, raw and flat, asserted on `trendparse.backs`): the reviewer's v20, v21, v22, c1 to c4, plus C5, a lower middle year, an unknown-qualifier middle year, two single-row tables (one passage, two passages), two comparatives, comparative plus C4, table plus prose in both orders, and a down claim. The full-route twin blocks; the gap pair alone and with a later or earlier-than-X year still back.
  Some of these also export on main through the older T-304 paths, so the direct (trendparse) assertion is the one that matters.
- Attack scripts vs origin/main, raw and flat: unchanged from round 1 (0 INV/EDGE block->export, 0 export->block, 0 errors; HON recovered p01, r2-17, the T-347-variants p01 twin). No HON lost.
- Full suite on code head `3496d535`: 12237 passed, 8 skipped, 30 xfailed, 0 failed, 0 test errors.
