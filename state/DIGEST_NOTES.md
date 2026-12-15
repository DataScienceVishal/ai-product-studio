# Notes for the next digest

Runs add one line per notable result. The Desk clears this back to the header after sending.
- run 4290: T-493 merged (31978268). Claim checker now fails closed on stacked scale words ('£250 thousand million') and on odd unit words after a £ figure ('£5 mil', '£5 mm'); reviewer checked 164,666 spelling pairs: 0 invented figures export (main let 17,815 through), no new honest blocks. Full backend suite green (15,565 passed).
- run b5b1: T-495 merged (a0961a51). Claim checker now fails closed on 'bln', 'grand', 'thou', 'lakh', 'crore', 'mrd' after a £ figure ('£5 grand' no longer passes as '£5'); reviewer: 378 invented pairs blocked (main let all through), full suite 15,891 passed, 0 failed. Small cost: '£2m bill' now blocks; fix queued as T-496 with a two-space '£5  bln' leak.

- run 2fb0 (T-496, tender claim checker): branch closes 10,230 of 15,714 invented '£5 <scale word>' spacing/bracket/dash spellings that export on main (now 0), recovers honest '£5m bill' / '£5m grand total'; reviewer found one honest false block left (R1-1, '£5 million.' before a new sentence), so not merged yet; next run finishes it.

- run 9bc4 (11:50Z): tender drafting T-496 merged to main (1c602b90). Unusual ways of writing pound figures ('£5  bln', '£5m bill bn', '£5 M&S') can no longer let an invented amount through the claim check. Honest '£5 million. The...' sentences still pass. Reviewer PASS; full suite 16,005 passed, 0 failed. Leftover low items are in T-497.
- run 9bc4: tender drafting T-497 merged (fa2cf94c). A pound sign that a PDF wraps onto the next line ('£' then '5 bln') is now still read as a pound figure, so the odd unit word fails closed. Reviewer PASS; full suite 16,018 passed, 0 failed. New low task T-498: a '£' table header can bind to the wrong year's cell (pre-existing).

- Run 31de (12:19-13:00Z): tender claim checker T-494 slice 1 merged (f37418cc). 22 kinds of short invented credential tails that exported on main now block ("and we are reviewed/BCorp/shortlisted/on the DPS", "and we have EL", "and we have a fleet"), and 12 honest phrases stop false-blocking ("as listed below", "where permitted", "tried and tested"). Reviewer needed 3 re-checks and caught two loopholes before merge (framework phrases, semicolon split). Full suite 16,124 passed, 0 failed. Slice 2 (allowlist + wider possession/prefix forms) stays on the board.
