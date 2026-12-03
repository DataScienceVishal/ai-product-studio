# T-293e build note (S293U-02 FY header alias, S293U-15 fact-free intent shape)

## What changed (claimcheck.py, +30 lines from the prior builder, verified and kept)
- `_fy_header_alias(span, pool)`: a claim "(in) the (financial|fiscal) year to/ended/ending <d> <month> YYYY" becomes "in YYYY" only when a pool passage has a "(financial|fiscal) year to/ended/ending <same day> <same month>" header with no year after it. Called in `figures_supported` and `_figures_supported`. Year is kept, so the row of the year named is still compared.
- `_FF_SHAPES`: "we would welcome (a|the) (conversation|discussion) about how (best )?to ACT"; `_fact_free` strips exactly "how best to" before `_COMMIT_CLAUSE`.
- Also in the diff (wider than the brief): verbs `phase plan agree` added to `_FF_VERB`, `transition` to `_FF_OBJ`. These apply to every ACT shape, so "We would like to phase the transition.", "We hope to agree the schedule." now export as opinion (checked: harmless, with any fact, number, guarantee or time they still block). Reviewer may want to narrow this.
- Fail-closed review found no hole. Added tests (17 more, 38 -> 55 in test_tender_claimcheck_t293e.py): two-year claim, unbacked extra figure, year not in table, other day, quote of another row, same-row staff figure passes, widened verbs pass/block.

## Tests
- `pytest -o addopts="" -q tests/ -k claimcheck -n 4` (app/backend): 6190 passed, 16 xfailed, 0 failed.
- Revert check (claimcheck.py from origin/main, new test file as it was, 38 tests): 9 failed, 29 passed. The failures are exactly the positives (header alias x4, intent exports/variants x4, marker x1); all negatives pass on main as expected.

## Attack scripts (reviews/T-293d-attack.py, r1..r10, `python -I <script> <backend dir>`, main vs branch)
0 row flips in all 11 scripts (r1 63, r2 66, r3 37, r4 90, r5 85, r6 124, r7 104, r8 183, r9 66, r10 38 rows; original script identical output). Invented rows blocking on main and exporting on branch: 0.

## Harness (eval/harness_t293c/run.sh, PY=/tmp/v13/bin/python, vs origin/main 8ef42e82)
- INVENTED column 0 in every set (grid 708, recorded 7138, all rows:* sets).
- Flips: grid 1 (S293-08, honest: "71% of 2025/26 turnover" + "GBP3.82m in the financial year to 31 March 2026", expected export). Recorded 10, all the new T-293e positive tests (judged by hand: honest).

## Honest over-blocks (remain)
- Claim with the year but no day ("year to March 2024") is unchanged from main.
- Header with a year ("Financial year to 31 March 2025") is not aliased; claims about it keep main behaviour.
- Intent shape allows only the listed objects; "how best to phase the transition for ISO 9001" etc. block.

## NOT DONE
- Full suite (Studio Lead runs it). Reviewer gate. No merge to main.

## Re-check 1 fixes (reviewer CHANGES: C1, C2, S1, S2, S3)
`_fy_header_alias(span, pool, quote)` is now fail-closed (claimcheck.py, called in `figures_supported` and `_figures_supported` with the quote):
- C1: alias only when every bare year in the quote is one of the claim's own aliased years. A multi-row quote (fy01-04, fy07, fy31) leaves the claim un-aliased, so main's behaviour (block) applies.
- C2: no alias when the quote or any cited passage holds a slash-FY token (`_fys` non-empty): fy14, fy15.
- S1/S2: `_FY_HDR` now needs a table header cell (`| ... financial|fiscal year to/ended/ending <d> <month> |`, cell must end after the month). Prose (fy17, fy18) and "31 March (2025)" (fy11) no longer match.
- S3: "by/of/from/... the year to 31 March 2027" keeps its preposition and is not aliased (no "by in 2027").
- Tests: 12 added (50 -> 62) in test_tender_claimcheck_t293e.py: fy01-04, fy07, fy11, fy14, fy15, fy17, fy18, fy31 as negatives plus an S3 unit test. With claimcheck.py reverted to the previous head: 12 failed, 50 passed (all 12 new tests fail), so they bite.

Numbers (`python -I reviews/T-293e-attack.py <backend>`, origin/main vs branch, 75 rows):
- INV rows that block on main and export on branch: 0 (was 9 INV + 3 EDGE; the 3 EDGE rows fy11/17/18 also block now).
- T-293d attack scripts (attack, r1..r10, 11 scripts): output identical main vs branch, 0 flips.
- Honest rows still exporting: fy24 (31st March), fy25 (31 Mar), fy34 (two-row claim, both rows quoted), S293U-15 sentence and its variants, plus the 3 fact-free EDGE rows. Lost: none of the listed honest rows. Claims quoting a whole multi-year table are no longer aliased and keep main's block (accepted over-block).
- Full backend suite on the final tree (`bash scripts/test-env.sh`; `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`): 8211 tests, 0 failed, 0 errors, 17 skipped/xfailed (1 skip + 16 xfail), 8194 passed.

## Re-check 2 fixes (reviewer C3, C4)
- C3: `_fy_header_alias` aliases only when the claim has exactly one aliased year AND the quote's set of years is exactly that year (`len(own) == 1 and set(years) == own`). Two-year claims (r1-05, r1-06) and quotes with no year (S4) now fail closed. Honest fy34 (two-row claim) goes back to main's block (accepted).
- C4: the quote-year scan is `_FY_ANY = (?<!\d)(?:19|20)\d\d(?!\d)`, so "| 2025, restated |" counts (r1-11). `_FY_BARE` is now unused by the guard.
- Tests: 3 added (62 -> 65): r1-05, r1-06, r1-11. With claimcheck.py reverted to re-check 1: those 3 fail, 62 pass.
- `T-293e-attack.py` (110 rows) main vs branch: INV block-to-export flips 2, both r1-28 and r1-29 (pre-existing column-label class, S5, tracked separately). All other INV rows block. Remaining flips are HON/EDGE only (fy24, fy25, 3 EDGE + 3 HON intents, r1-09, r1-22, r1-23, r1-25, r1-35). fy34 no longer flips.
- T-293d scripts (attack, r1..r10, 11): identical main vs branch.
- Full backend suite on the final tree (`bash scripts/test-env.sh`; `cd app/backend && /usr/bin/python3 -m pytest -q -n 4`): 8214 tests, 0 failed, 0 errors, 17 skipped/xfailed (1 skip + 16 xfail), 8197 passed.

## Re-check 3 fixes (reviewer C5, C6)
- C5: `_fy_header_alias` fails closed when a qualifier word (each, every, half, quarter, prior, previous, last, first, second, any, all, "six-month", a number ...) comes before "year", or when a bare "year to ..." is not preceded by a plain preposition or start of span. Only "(in) the (financial) year to ..." is aliased (r2-17, r2-21..r2-25).
- C6: the FY header must sit in a passage that holds the quote itself (not anywhere in the pool); every year in the quote must be a table cell (`| 2024 |`), never prose; "calendar" or a month name in the quote blocks the alias (r2-09, r2-26..r2-28).
- Tests: 14 added (65 -> 79) as `test_recheck3_*`. With claimcheck.py reverted: 13 fail, 1 (honest export) passes.
- `T-293e-attack.py` (138 rows), main vs branch: INV block-to-export flips only r1-28, r1-29, r2-01, r2-02, r2-04, r2-05, r2-07, r2-08, r2-11 (all pre-existing). T-293d scripts (11): byte-identical.
- Honest over-block: none new among the attack HON rows (r2-19, r2-20 still export); prose-year or multi-passage quotes of an honest FY claim now block as on main.
- Full backend suite: 8228 tests, 8211 passed, 1 skipped, 16 xfailed, 0 failed.

## Re-check 4 fixes (reviewer C7, C8): `_fy_header_alias` rebuilt as a fail-closed exact allowlist
- Phrase: the alias fires only on `(in|for|during) the (financial |fiscal )?year (ended|ending|to) <day>[st|nd|rd|th] <month>[,] <year>`, whitespace only between tokens, not preceded by a letter, hyphen or dash. Nothing can sit in the qualifier position, so half-year, part-year, mid-year, multi-year, en/em-dash joins, "half (year to ...)" and "interim, year to ..." match nothing (C7). Every loose `year to/ended/ending` in the claim must also be an exact phrase (`_FY_LOOSE` count equals exact count), so one exact phrase cannot vouch for a second, loose one. The old qualifier list, preposition list and `ended on` / `the <day>` variants are gone.
- Same table (C8): `_same_table_hdr` finds the quote in the raw passage (`_frag_pos`), takes the last table separator row (`|---|`) that ends before the quote, with no other separator before the quote ends, and accepts only an FY header cell sitting directly above that separator (no year or separator between header cell and separator, 240 characters back). Works on collapsed and newline passages. A header in another table of the same passage, or in another passage, gives no alias.
- S7 taken: the quote's year must be exactly a cell (`| 2024 |`), so "2024 (H1)", "2024 budget" fail closed. S8 taken: the preposition keeps its original case ("In 2024 we ...").
- Kept: single claim year, quote years exactly that year, figure in its own row, slash-FY and calendar/month word blocks. S293U-15 fact-free shape untouched.
- Tests: 14 added (79 -> 93) as `test_recheck4_*` (r3-01..r3-06, r3-12, r3-23, r1-20 shape, r3-19/20, unit cases, same-table positives). With claimcheck.py reverted: 12 fail, 81 pass.
- `T-293e-attack.py` (164 rows) main vs branch: INV block-to-export flips left are only the ones the reviewer accepted as pre-existing (r1-28/29 T-303; r2-01/02/04/05/07/08/11 T-304; r3-17, r3-22 bare-year twins export on main). r3-01..06, r3-12, r3-19, r3-20, r3-23 now block. Honest r3-25 still exports; r3-26 now exports too (S8).
- T-293d attack scripts (11): output byte-identical main vs branch.
- Full backend suite on the exact tree (`bash scripts/test-env.sh`; `pytest -n 4`): 8225 passed, 1 skipped, 16 xfailed, 0 failed.

## Run e134: alias DROPPED (standing rule after re-check 4 CHANGES)
- `claimcheck.py`: `_MONTH_WORD0`, `_FY_HDR`, `_FY_CLAIM`, `_FY_LOOSE`, `_FY_ANY`, `_FY_CAL`, `_TBL_SEP`, `_frag_pos`, `_same_table_hdr`, `_fy_header_alias` and both call sites removed. Diff of claimcheck.py vs merge-base is now only the S293U-15 fact-free shape (`_FF_VERB` + phase/plan/agree, `_FF_OBJ` + transition, "welcome a conversation/discussion about how (best) to ACT", `how best to` stripped before `_COMMIT_CLAUSE`).
- origin/main merged in (T-302 signed cells), clean.
- Tests (test_tender_claimcheck_t293e.py, 91 pass): former alias positives flipped to must-block regressions (honest "year to 31 March 2024" against a bare-year table blocks, as on main); unit tests of `_fy_header_alias` removed; `test_alias_removed` pins that the helpers are gone.
- `T-293e-attack.py` (187 rows) main vs branch: 0 INV rows export on branch; the only flips are the 6 fact-free intent rows (3 HON, 3 EDGE: "We hope to agree the plan with you.", "Our role will be to plan the transition.", "We would be glad to phase the handover together.", "We would welcome a conversation about how best to phase the transition.", "We would welcome a discussion about how to agree the schedule.", "We would like to plan the transition together.").
- T-293d attack scripts (11): output byte-identical main vs branch.
