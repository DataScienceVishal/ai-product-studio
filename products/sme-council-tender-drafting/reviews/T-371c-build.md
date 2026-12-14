# T-371c build note: H11 fixed (T-365 review F4)

## Cause
`_near_words(label=True)` in `app/backend/app/tender/claimcheck.py` blanked the whole after-gap of a figure that is a label's value and is followed by
another `label: value`. "Emergency repairs: 4 hours Urgent repairs: 24 hours" gave "4" no right-hand words, so the count test could not match the claim's unit "hours" and blocked an honest claim.

## Change (round 2, after review C1)
- `_unit_leads(text)` (lru-cached, linear): within one chain of `label: value` pairs, a word is a unit lead only when it starts the gap before the next label in 2+ places with different words after it AND the chain's last value (no label after it) also carries a word ("20 days"). A noun shared by sibling labels ("Vans North: 12 / Vans South: 9", last value bare) is never listed.
- `_near_words` keeps only that one word, and only when the gap has 2+ words. `_gap_words` regex is reused by the `w` lambda (review S3).
- Residual: sibling labels whose last value also carries a trailing word ("Vans North: 12 Vans South: 9 vans") would still read "Vans" as a unit.

## Tests
- Strict xfail removed. H11 in HON twins plus `test_h11_twin`; honest U01-U05 and invented V01-V08 as before.
- Added the reviewer's invented probes A1-A6, A11, A12 to the invented set (4 forms each): all block. On the c922fd67 code they fail (32 failures), so they go through the new path.
- Labelpairs file: 335 passed. Full backend suite on the final head: 14043 passed, 73 skipped, 36 xfailed, 0 failed (498 s, `-n 4`).
