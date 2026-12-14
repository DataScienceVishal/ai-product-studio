# T-371c build note: H11 fixed (T-365 review F4)

## Cause
`_near_words(label=True)` in `app/backend/app/tender/claimcheck.py` blanked the whole after-gap of a figure that is a label's value and is followed by
another `label: value`. "Emergency repairs: 4 hours Urgent repairs: 24 hours" gave "4" no right-hand words, so the count test could not match the claim's unit "hours" and blocked an honest claim.

## Change (narrow, generic, no probe strings)
- New `_unit_leads(text)` (lru-cached, one linear pass over the figures): stems of words that lead the gap between a label value and the next label in
  two or more places with different words after them ("hours" before "Urgent repairs" and before "Routine repairs"). Same idea as the labelpairs repeated-first-word unit rule.
- In `_near_words`, in the label-next case, the gap is still dropped, except its first word when the gap has 2+ words and that word is in `_unit_leads(text)`. Only that one word is kept.
- A single-word gap ("12 Offices: 3") is never kept, and a word that leads one gap only is never kept, so a neighbouring label never lends its word as a unit.
- Block-only direction preserved: nothing was added to any allow path outside this unit word.

## Tests (`tests/test_tender_labelpairs_t365.py`)
- Strict xfail removed; `test_h11_twin` plus H11 now in the HON twins (4 forms).
- Honest twins U01-U05 (raw, flat, chunked, form feed) must export. Invented twins V01-V08 (wrong unit, wrong figure, another label's figure, another label's figure with wrong unit, unit borrowed from a neighbouring label, "Urgent hours" borrowed) must block in all four forms.
- Check without the fix: 17 tests fail (H11 and U01/U02/U05); V01-V08 pass both ways, so the invented twins are not made to pass by the fix.
- Labelpairs file: 303 passed. Full backend suite on the final code head: 14011 passed, 73 skipped, 36 xfailed, 0 failed (477 s, `-n 4`). No currently blocked invented probe in labelpairs/claimcheck tests started to export.

## Residual risk
A text whose gaps repeat a first word with different labels ("4 Offices Alpha: 3 Offices Beta: 2") would treat "Offices" as a unit; this is the same limit the labelpairs unit rule has. Reviewer: look at `_unit_leads` and the `_near_words` branch.
