# T-282 build note: backstop_reached row flag

Branch `p/sme-council-tender-drafting/T-282` (from T-281 review suggestions 1, 2, 4).

- `extract.py`: rows written by a capped run now carry the same code as the pack note (`cap_reached` or `backstop_reached`) instead of always `cap_reached`. On a tie (`room_total <= room_live`) the note is `backstop_reached`, because removing items frees no room.
- `tender.tsx`: `FLAG_TEXT.backstop_reached` = "This pack has reached its overall item limit, so some items were not added".
- `DESIGN.md` (~line 254): documents `backstop_reached`, the tie rule and the row flag.
- Tests: backend backstop test now checks row flags; new tie test; new frontend row-flag test. Without the fix 2 backend tests and 1 frontend test fail (checked).
- Results: backend 4674 passed, 1 skipped, 8 xfailed, 0 failed; vitest 271 passed; `tsc -b` clean.
- Not touched: claimcheck.py. Suggestions 3 and 5 of the review left as is.
