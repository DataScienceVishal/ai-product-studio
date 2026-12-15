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
