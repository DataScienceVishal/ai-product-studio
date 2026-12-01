# T-273 build: claimcheck gaps from the T-271b review

Branch `p/sme-council-tender-drafting/T-273` off main. Code commit 268960fa. Files: `app/backend/app/tender/claimcheck.py`,
`app/backend/tests/test_tender_claimcheck_t273.py` (new, 576 tests). Offline, no model calls, no spend. All examples are invented;
no spent eval set (T-242/T-242b/T-245/T-247) was read or used.

## Changes
1. Around-the-clock family. `_VL_CORE` now holds `(around|round)[ -]the[ -]clock`, `(all|every)[ -]year[ -]round` and `24/7` (also `24-7`,
   `24 / 7`), with hyphen, unicode-hyphen and space variants. `_COMMIT_CLAUSE` and `_HEAD_COMMIT` got the same
   hyphen/space variants (before: only the spaced "around the clock" in `_COMMIT_CLAUSE`).
2. Label and value on separate segments ("Uplift: none", "Fees: nil", "Fees\n---\nnil", "Uplift\n\nnone"). New `_LV_LABEL` (commercial
   nouns only: uplift, increase, rise, fee, charge, cost, surcharge, price/pricing, rate) and `_LV_VALUE` (none, nil, nought, no
   change/uplift/increase/fee/charge/cost) with `_label_value(prev_words, seg)`; `_uncovered_clause` tracks the previous segment's
   outside-bracket words and returns the value segment as an uncovered clause. It does not need the label to be heading-shaped
   (needed for "Charges: none", "Costs: none", where the label word is a predicate word).
3. Trailing segment after a cite ("[E-1]: weekend rates."): the tail check now also fires on weak heading nouns (`_HEAD_VERBLESS`) and
   on a label/value pair, not only on strong terms.

## Item 3 (honest headings), not changed
The 6 xfails in `test_tender_claimcheck_t271b.py::test_honest_headings_pass` remain. "Emergency procedures - <cited claim>" and
"Weekend rates: <value>" are the same shape at segment level; a generic exemption for listed words in a heading would also let item 2
("Rates: fixed") and the trailing "[E-1]: weekend rates." through. Telling them apart needs line-unit judging (the T-271 finding-1
work), which is out of scope for a generic offline fix.

## Fail-on-main evidence
Method: the exact diff was reverse-applied to `claimcheck.py` (giving main's code), the new test file run, then the fix restored.
On main: 253 failed, 323 passed of 576. The 323 passing are cases main already blocks (for example "round-the-clock", "24/7", plain
cited sentence control, `_label_value` is not called there) or helper-level assertions. Every distinct new behaviour (around the
clock / all year round variants, label/value splits, weak-noun tails) is among the 253 failures. With the fix: 576 passed.
Per-case caveat: not every parametrised cell fails on main, because main already blocks some phrase/layout combinations.

Superset grid (scratch script, main vs branch): 16 labels x 16 values x 7 separators x 3 layouts = 5,376 probes. Blocked on main and
passing on branch: 0. Newly blocked: 666 (112 involve honest-looking labels such as "Mobilisation plan" but only because the value is
a commitment such as "around the clock"; intended).

## Suites on the exact final code tree (commit 268960fa; this report is the only later change)
- Backend `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` (Postgres 16 local, venv from requirements-dev.txt):
  **4100 passed, 1 skipped, 8 xfailed, 0 failed** (561 s). Baseline on main 3524 / 1 / 8 / 0; +576 new tests, nothing regressed.
- Frontend: not touched, not run.

## Risk for the reviewer
- Weak nouns in the trailing segment now block ("... [E-1]: weekend rates.", "... [E-1] - service credits."). An honest tail such as
  "[E-1]: emergency procedures" now fails closed. This is the known finding-1 trade-off.
- `_LV_LABEL` includes "rates" and "price": "Rates: none" blocks. Fails closed.

## Review round 1 fixes (T-273-review.md, CHANGES)
Code commit ccdff847, test hardening b238e00a; origin/main (T-275, 45ac112) merged in first.
- C1: the `24` pattern is now `24\s*[/‐‑-]\s*7` (disjoint classes, linear). The other new regexes (around/round-the-clock,
  year-round, day-and-night, `_LV_*`) have literal words between their separator classes or one class only, so no overlapping adjacent
  quantifiers. Timing test: 29k hyphens, " -" x 14.5k, 29k U+2010, 29k spaces, best of 3, under 0.5 s (measured about 0.03 s; the old
  pattern took 2.6 to 3.6 s). A single-run first version failed once under full-suite load (0.53 s), hence best-of-3.
- C2: new shared `_VL_STATE` (fixed|frozen|held|locked|capped|unchanged|guaranteed|protected|stable|static) used by both `_VL_CORE`
  and `_LV_VALUE`; `uplifts?` added to the `_VL_CORE` label list. Also `year[ -]round` (with or without all/every) and `day and night`.
  Precedence comment added above `_LV_LABEL`.
- Tests: `tests/test_tender_claimcheck_t273b.py` (456). Fail-before: with the previous claimcheck.py 291 failed, 165 passed; with the
  fix all pass. Honest cases pass: "Conflicts of interest: none", "Subcontracting: none", "Increases in headcount: none",
  "[E-1]: see Appendix B.", and a claim covering "Fees: nil" itself.
- Still open (reviewer non-blocking): bracket and semicolon tails ("[E-1] (service credits).", "[E-1]; service credits.",
  "[E-1] (fees: none).") and the `24-7-2026` reason wording.
- Full backend suite on the final code tree (b238e00a, merged with main): **4557 passed, 1 skipped, 8 xfailed, 0 failed** (525 s).
