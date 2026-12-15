# T-490c build: B-488-3 and B-488-4

Branch p/sme-council-tender-drafting/T-490c. Code: app/backend/app/tender/claimcheck.py. Tests: app/backend/tests/test_tender_claimcheck_t490c.py.

## B-488-4 (extra-figure check, safety)
- New `_UNIT_ALT` (millions?, thousand, mln, mio, mn, mm, bn, m, k), word-bounded, used by `_AFTER_WORD_FIG` and `_STRAY_SEP_AFTER`; `_UNIT_MULT` gains thousand, millions, mn, mln, mio, mm.
- `_GROUP_SEP` gains middle dot, underscore, U+066C. A space before a 3-digit comma group ("5 ,000,000", "5,000 ,000") and an exponent ("5e6") are read as the same figure.
- Lookalikes ("£5 mnemonic", "£5 MMR", "£5 thousandth") fail the word boundary: read as value 5, not a unit, so they do not match a 5m claim (exports, as any "£5 word").
- Unknown units (Turkish-i forms, T-486) still block.

## B-488-3 (support side)
- `_SCALE` reads mn, mln, Mio as million for pound figures only (bare "5 mn" stays unread). "MM"/"mm" deliberately NOT read as support (mm = millimetres); they only block in the extra-figure check.
- `_join_space_groups` (in `fact_tokens`): "£12 500", "£5 000 000" (space, NBSP, thin, narrow NBSP) join only after a pound sign, 1-3 digit lead, exact 3-digit groups, and only when the figure then ends (end, punctuation, or per/each/and/or/in/for/to/of/plus/pa).

## Left failing closed on purpose
- Dotted "£5.000.000" (ambiguous with decimals), "£12 500 staff" (two numbers possible), "£5 MM", "£5 millions" as support, bare "5 mn" with no pound sign, "£5 000" vs 5m, malformed groups ("£12 50", "£12 5000", "£1 2500").
- Known borderline: "£12 500, 300 staff" is joined to 12,500.

## Tests
- `pytest tests/test_tender_claimcheck_t490c.py -q`: 69 passed.
- `pytest tests/test_tender_claimcheck*.py tests/test_scripted_ai_claimcheck.py -n 4`: 11638 passed, 59 skipped, 45 xfailed, 0 failed (includes t480/t483/t486/t488-related files). Full 15k suite not run.
- Env note: needed local Postgres (role studio) and hypothesis installed.

## Fix 1 (reviewer CHANGES)
- Problem: `_SPACE_GROUPED_GBP` treated end of text as "figure ends", so a model-cut quote "Price £12 500" (passage "... £12 500 units sold.") joined to £12,500 and exported.
- Fix: end of text is no longer a terminator (`fact_tokens` has no passage, so it fails closed). A figure joins only when punctuation or a joining word follows inside the text read. "of" dropped from the joining words. Regex rewritten verbose with comments.
- Cost: a quote that stops exactly at a grouped figure with no closing punctuation ("Price £12 500") is no longer supported by it; quotes that include the full stop still are. Claim "£12" against "£12 500" now reads as on main (exports, as main did).
- Tests: 4 reviewer rows plus an "of" row added as must-block; one honest "£12 500." row must-export. Existing support rows now pass quotes with a closing full stop.
- Runs: t490c file 75 passed; all claimcheck files: 11644 passed, 59 skipped, 45 xfailed, 0 failed (-n 4).

## Fix 2 (run 9117, e6b0df90): join removed
`_SPACE_GROUPED_GBP` and `_join_space_groups` are deleted; `fact_tokens` is back to main's behaviour, so '£12 500' / '£5 000 000' fail closed as on main. The re-check-1 leak rows ('Price £12 500.' / 'Price £12 500,') are must-block tests, and a test pins the accepted cost (honest '£12 500.' blocks). Kept: mn/mln/Mio support-side scale and the B-488-4 extra-figure reads. Full backend suite on e6b0df90: exit 0, 0 failed. Reviewer re-check 2 PASS.
