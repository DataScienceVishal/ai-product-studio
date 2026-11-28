# T2 extract variance: diagnosis (T-225)

## Cause
Harness bug, not model instability. `eval/run.py:221` (in `_extract`, line 208) did:

    found = ex.merge_items([...new chunk items...], found)

`merge_items(items, existing)` (`app/backend/app/tender/extract.py`, `merge_items`) returns only the *kept new* items; it drops anything matching `existing` and never returns `existing` itself (the app relies on that, `extract.py` `_extract` computes `fresh` the same way). So each chunk's call REPLACED `found` with that chunk's items that were not duplicates of the previous `found`. The result holds only the last chunk (pages 5-7 of 7-page packs: chunks are pages 1-5 and 5-7), minus items that duplicate chunk-1 items on overlap page 5/6. Evidence: every recorded item in `eval/results/T2.jsonl` has source_page 5-7 (S04), 9-10 (S08), 5-7 (S12); none from earlier pages.

The variance is then just overlap dedupe: S12 p1 returned 1 item because nearly all last-chunk items matched chunk-1 items (same ref, adjacent page) and were dropped, while p0 had few matches. Not the app write path: the harness never touches the DB, and ai_cache is cleared per live item (`CACHE_CLEAR_PHASES`, `run.py:40`), so calls were real.

## Valid measure of model stability?
No. T2 extraction counts (and any A1-A3 style score computed from them) cover one chunk and are distorted by dedupe luck. Ledger calls (7/pass, all succeeded, 2,000-5,200 output tokens) show the model itself was steady. The app path (`extract.py` `_extract`) merges correctly (`merge_items(found)` over all chunks), so product behaviour is not affected. T2 draft/claim-check items are unaffected. E1 or any earlier scored extraction run through this harness has the same defect.

## Fix
Branch `p/sme-council-tender-drafting/T-225`: `found += ex.merge_items(new, found)` (3 lines incl. comment). Test `test_extract_item_keeps_items_from_every_chunk` fails without it; `tests/test_tender_eval.py` 203 passed. Existing T2 extraction results should be discarded; re-measure extraction live (spend, needs approval). Past T2 extraction ledger spend is not recoverable as extraction evidence.
