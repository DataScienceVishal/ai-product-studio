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
