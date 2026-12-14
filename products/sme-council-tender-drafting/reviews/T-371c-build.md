# T-371c build note: H11 fixed (T-365 review F4)

## Cause
`_near_words(label=True)` in `app/backend/app/tender/claimcheck.py` blanked the whole after-gap of a figure that is a label's value and is followed by
another `label: value`. "Emergency repairs: 4 hours Urgent repairs: 24 hours" gave "4" no right-hand words, so the count test could not match the claim's unit "hours" and blocked an honest claim.

## Change (round 3, after re-check C1b: closed unit list)
- The chain heuristic is gone. `_unit_leads(text)` (lru-cached, linear) now lists a word only if it is in a closed list of time units (second, minute, min, hour, hr, day, week, fortnight, month, quarter, year; stemmed like the rest of claimcheck) AND it starts the gap before the next label in 2+ places with different words after it. Any other word ("Vans", "Staff", "Offices") is never kept, whatever follows it, so nothing after the last value (trailing words, next lines, next sentences) can matter.
- `_near_words` keeps only that one word, and only when the gap has 2+ words. `_gap_words` is shared with the stem lambda.
- No U twin needed a non-unit word; U01-U05 are unchanged (all use hours).
- Limit: "working days" / "per cent" gaps are not kept (fail closed; the lead is "working"/"per").

## Tests
- Strict xfail removed; H11 in the HON twins plus `test_h11_twin`; honest U01-U05; invented V01-V08, A1-A6, A11, A12, and the re-check's B1-B11 and B13 (4 forms each): all block.
- On the f7e46438 code the B twins fail (48 failures), so they hit the changed path.
- Labelpairs file: 383 passed. Full backend suite on the final head: 14091 passed, 73 skipped, 36 xfailed, 0 failed (498 s, `-n 4`).
