# T-497 review: F-6, a pound sign wrapped onto the next line

Branch `p/sme-council-tender-drafting/T-497` @ 9caf9820 vs `origin/main` @ d5670972 (product code identical to 1c602b90). Reviewer run 2026-12-15.
Files: `app/backend/app/tender/claimcheck.py` (one line: `_NUM`, line 112), `tests/test_tender_claimcheck_t497.py` (new, 13 rows).

**Verdict: PASS**

## Summary
`_NUM` now accepts `£`, optional horizontal space, at most ONE `\r?\n`, optional horizontal space, then the digits. The F-6 forms (`£\n5 bln`, `£\r\n5 bln`, `£ \n 5 bln`) now read as pound figures, so the T-493 unread-scale rule blocks them against `£5`. Honest wrapped forms (`£\n5m` against `£5m`) export. Two line breaks, CR alone and U+2028 still leave the figure bare, so those fail closed (they block against a `£` claim).

Differential evidence: two probe scripts ran `apply_rules` on main (worktree of origin/main) and on the branch, side by side.
- **Grid 1:** 4,388 cases. 4 sentence leads x 17 claims x 32 evidence forms. The forms cover wrapped `£`, CRLF, NBSP/tab around the break, two breaks, `£\r5`, `£ 5`, wrapped `£` with `bln`/`mil`/`(bn)`/`%`/`/m`/`staff`, value-mismatched pairs (`£6` vs `£\n5`, `£50`, `£5.5`), and table-style text (`Price £\n5 staff`, `Item | Price £\nCleaning | 5`, `Cost (£)\n5\nStaff\n6`, `Turnover £\n2024 5m\n2025 6m`, `Staff\n5\nTurnover £\n6m`). Each case ran in two modes: **raw** passages with their line breaks (the unit-test harness form), and **prod**, the `check_draft` form (`passages = flat_passage(t)`, `kept = t`).
- **Grid 2:** 260 cases. 9 trend/year tables with a `£` column header followed by a newline, against 14 growth, fall, delta, year and staff claims (several value-mismatched: `£7m`, `£4,000`, `+£2m`, `5 to 7 staff`). Each ran with the model quote flat and with the model quote returned WITH its line breaks.

Results:
- **116 cases newly export on the branch.** All 116 are value-matched, or they are exactly what main already does for the flattened form of the same passage. I checked this mechanically: every raw-mode newly-exporting case was compared with main's prod (flattened) verdict. The only 4 cases where main's flattened path blocks are claim `£\n5m` vs evidence `£\n5 million`, an honest match that main blocked because it read the claim's `5` as bare. **No value-mismatched pair that blocks on main exports on the branch.**
- **301 cases newly block.** These include all F-6 forms on the evidence side, and on the claim side `£ \n 5 bln` (a draft sentence) against every `£5` form. Also newly blocked: claim `£\n5` against bare `5` / `5 staff`, the stricter and intended direction, since a pound claim needs a pound figure.
- **Grid 2:** the only changes are 5 cases with a line-broken model quote (block on main, export on branch). Every one is identical to main's verdict when the same quote is flat (main exports those too). So they bring the newline form level with the space form, not a new leak. They are listed under pre-existing issues below.
- **Performance:** the new group is bounded (`[ \t ]*` then at most one `\r?\n`), so there is no nested quantifier and no backtracking blow-up. Branch vs main `_NUM.finditer` timings: `£` + 50,000 newlines 0.0011 s vs 0.0011 s. `("£" + 50 spaces + "\n") x 50,000` (2.6 MB) 0.18 s vs 0.13 s. `"£ \n " x 50,000` 0.012 s vs 0.013 s. A whole `apply_rules` with `£` + 50,000 `"\n "` pairs in the draft took 1.11 s vs 0.98 s. Both grow linearly.
- **Tests:** `pytest -o addopts="" -q -p no:randomly -n 8` on t497, t496, t495, t493, t492, t490c gave **763 passed** in 36.9 s.

`_NUM` call sites checked: `fact_tokens`, `_fig_text`, `_paren_backs`, `_signed_cells_only`, `_forward_tail`, `_bound_cover`/`_cover_conflict`/`_cover_bound`, `_direction_conflict`, `_missing_in_context`, `_counts_ok_in`, the FY/year-row checks, `_prior_cmp_conflict1`, `_trend_bound`/`_t_rowfigs`, `_fy_attached` and `_uncovered_invented`. All of them use `m.start()`, `m.end()`, `m.group(1..3)` or `_fig_text`. The only behavioural change is that `m.start()` can now sit on the previous line, which is the same as the `£ 5` case main already handles (F-2). The grids above exercise the cover, count, trend and year paths through `apply_rules`. `cite._NUM` is a different regex and is unaffected.

## Critical issues
None.

## Observations and suggestions (non-blocking)

**O-1. In production, the evidence-side F-6 leak was already closed on main.** `check_draft` (`claimcheck.py:5669`) runs `flat_passage`, so every rule except the trend table parser sees `£ 5 bln`, never `£\n5 bln`. F-2 already handled that form. Proof: prod-mode `£5` vs `£\n5 bln` is **block on main and on the branch**. The F-6 rows in the T-496 review came from calling `apply_rules` with unflattened passages. So the live effect of T-497 is:
- (a) the draft side: a claim sentence holding `£\n5 bln` now fails closed (main exported `£ \n 5 bln` against `£5` in prod mode, the branch blocks it);
- (b) a model `evidence_quote` returned with line breaks;
- (c) the `kept` text the trend parser and `unreadable_table` read.

The change is still right, because `_NUM` should not depend on its caller having flattened the text. The tests, however, only exercise the raw-passage harness form. **Suggestion:** add 2 rows that go through the production shape: `passages={1: flat_passage(q)}, kept={1: q}`, plus a draft-side row with claim `£ \n 5 bln [E-1].` against evidence `£5`, which must block. That pins the path that actually changed in production.

**O-2. Pre-existing on main (not caused by T-497): a `£` column header binds to the first cell below or after it.**
- Flattened, `Price £\n5 staff` reads as `£5`, so `Our price is £5 [E-1].` exports on both trees.
- `Turnover was £2024 [E-1].` exports against `Turnover £\n2024 5m\n2025 6m`, and `Turnover was £5m in 2025 [E-1].` exports against `2024 2025\nTurnover £\n5m 6m`. That second pair is value-mismatched (2025 is £6m), and it exports on main through the flat form.

The branch only makes the line-broken model-quote form match the flat form. **Suggestion:** queue a follow-up (F-9): a bare `£` that ends a line, or follows a table header word, should not bind to the next line's first cell when that cell is a year or is followed by a count noun. Alternatively, `_year_cell_conflict` could treat `£<year>` as a year. Severity is low, because the model must still quote it as support.

**O-3. Scope check on the lead's exclusions (F-7 `£5 / bln`, F-8 `£5%`, capital-initial punctuation, S-2 `£5-million`).** I agree with them. The probe confirms `£\n2.50/mi`-style rates and `£\n5/m` are untouched, and neither is wrapped into a scale. Claim `£5` vs `£\n5%` now exports in raw mode, but that is exactly F-8 (`£5%` against `£5` already exports on main via the flat `£ 5%`), so it is in the deferred scope, not new.

**O-4.** The comment on line 112 is now 230 characters long. Consider moving the T-496/T-497 history to a comment line above the regex. Cosmetic.

## Evidence files
Probe scripts (reviewer scratchpad, not committed): `probe.py` (grid 1) and `probe2.py` (grid 2 + timings). Raw outputs are in `branch.json`, `main.json`, `b2.json` and `m2.json`, in the same scratchpad directory.
