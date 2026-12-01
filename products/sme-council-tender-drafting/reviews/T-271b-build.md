# T-271b build: fallback for T-271 (findings 2-4 and 6 only)

Branch `p/sme-council-tender-drafting/T-271b` off origin/main. Files: `app/backend/app/tender/claimcheck.py`,
`app/backend/tests/test_tender_claimcheck_t271b.py` (new). Offline, no model calls.

## Ported
- Finding 2: bracket text and trailing runs. New strong-only regexes `_VL_STRONG` / `_VL_STRONG_IN` (no weak heading nouns) are checked on
  bracket text (short time units only), on the last segment after a separator ("[E-1] - price freeze."), on gated segments, and on a later
  uncovered run ("; price freeze."). "Fixed pricing throughout", "Price lock", "Priority", "Zero surcharges", "next working day" block.
- Finding 3: "Within <Title Case>" exemption no longer applies to all/each/any/no/per/next/same, time units, numbers ("Forty-Eight") or
  commitment words ("Within Every Site", "Within Hours").
- Finding 4: `waiv(e[sd]?|ing|ers?)`, "around the clock", "all year round", "on all <=2 words> sites".
- Finding 6: Staffing test asserts the reason names the clause.
- Pure-addition strong terms in main's `_HEAD_VERBLESS`: uplift/increases none|nil, no (price|fee|cost) increase(s)/uplift/rise,
  fees/charges/costs/price none|nil.

## Not ported
Finding 1 entirely: no weak/strong tier, no `_line_unit_hit`, no `_uncovered_clause` line-unit block, no `_VL_HONEST`. Honest headings with
listed words fail closed exactly as on main (xfail test `test_honest_headings_pass`, reason "known limitation, T-271 fallback").
Also not covered (same as main): "Uplift: none" / "Fees: nil" with a separator between label and value (needs line-unit judging), and
"[E-1]: weekend rates." (weak words in a trailing segment).

## Tests
- New file: ~1,150 tests (mostly grid cells). Grid test: 9 main-list labels x 14 values x 7 separators (incl. the round-4 heading-in-between layouts) all block.
- Offline superset check (scratch script, main's claimcheck.py vs this branch): 15 labels x 16 values x 10 separators = 2,400 probes;
  blocked on main and passing here: 0; blocked here only: 0.
- Full backend suite on the final code tree (no code change after): 3513 passed, 1 skipped, 8 xfailed (6 new honest-heading xfails + 2 pre-existing), 0 failed. Run: `cd app/backend && python -m pytest` with Postgres 16 and requirements-dev.txt venv (progress dots counted; `-q` in addopts hides the summary line).

## Replay (`PYTHONPATH=app/backend python -m eval.replay_checker`, run from the product dir)
Output byte-identical to main (diff empty): E4 caught 40/40 (old, A, B); rule-6 unchecked A 37 / B 40; partial-clause flags A 1 / B 2.

## Risk
Strong terms are now also checked in bracket text and trailing segments; replay shows no movement, but live drafts may see more blocks on
phrases like "(zero downtime)". That fails closed.
