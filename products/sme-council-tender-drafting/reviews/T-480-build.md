# T-480 build: claim checker hardening (T-477 review re-check 1: S4, S5, S1, generator fix)

Branch `p/sme-council-tender-drafting/T-480` off origin/main (d8dbdcd9). Not merged.

## What changed
- **S4** `app/backend/app/tender/claimcheck.py`: `_STRICT_AFTER` (line ~1077) splits the bracket branch by opener: `(` takes only `)`,
  `[` only `]`. `_RESTATE_END_BRACKET` (~1098) is now a dict keyed by opener, used in `_same_fig_other_role` (~1105). A mixed pair
  ("(cover £5m]. excess).", "(aggregate]. excess).") fails closed; matched pairs still export.
- **S1** (done, small): `_AFTER_WORD_FIG` (~1088) now captures several dot groups ("5.000.000"); `_same_fig_other_role` (~1114) also tries
  the continental reading (dot = thousands, comma = decimal) when the figure is not a well-formed UK figure (`_UK_FIG`). "(excess £5.000.000)",
  "(excess 5,0m)", "(excess £5,0 million)" now block. Honest "£5,000,000", "£5.0m", "£250,000", "£2.5m", "£250,000.50" are unchanged.
- **S5** `eval/probes/T-477/grid_c1.py`: the oracle is the figure-free control on main (a 0->1 row is justified only if its control exports on
  main), not a copy of the fix regex. Grid extended with mixed-pair ends and figures "£5,000,000", "£5.0m", "£5.000.000", "5,0m". Offline.
- **Generator** `eval/probes/T-298/gen_r298.py` line 23: quote is now "public liability insurance".
- **Tests** `app/backend/tests/test_tender_claimcheck_t480.py`: 12 mixed-pair BLOCK, 16 matched EXPORT, 6 continental BLOCK, 5 honest UK EXPORT,
  2 UK-spelling-of-cited-figure BLOCK. The S4 and S1 rows fail on main's claimcheck.py.

## Grid (main = origin/main d8dbdcd9, branch = this tree), 125,664 rows, 0 errors
- main exports 51,849; branch 21,735.
- **0->1: 0** (so 0 new invented exports; 0 gains need a control).
- **1->0: 30,114** (fail-closed). On a 1-in-5 sample (25,133 rows, 6,024 1->0) every one is a mixed bracket pair (84) or a continental-figure
  row (5,940); none is any other shape. Most continental rows are in the grid because 2 of its 7 figures are continental spellings that main
  leaked.
- Hand probes: see the t480 test file.

## Suite
Full backend suite (`pytest tests`, exact final backend tree), counted from the progress output (addopts -q plus -q hid the summary line): 14,858 passed, 73 skipped, 52 xfailed, 0 failed, 0 errors, 0 xpassed.

## Risk
- Honest cost: an honest restatement written with a mismatched bracket pair now blocks (intended).
- A bare "(excess £5.000)" (no unit, thousands reading 5,000) is not treated as the cited figure; only the value-equal reading blocks.
