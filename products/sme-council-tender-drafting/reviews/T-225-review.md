# Review: p/sme-council-tender-drafting/T-225 (83c502f vs main)

Verdict: **PASS**

## Summary
`eval/run.py` `_extract` now does `found += ex.merge_items(new, found)` instead of `found = ...`. Before, `merge_items` returned only the new chunk's non-duplicate items, so each chunk overwrote the previous ones and only the last chunk was kept. Three files changed: run.py (1 line plus a comment), one new test, and NEXT.md.

## Evidence
- `tests/test_tender_eval.py` on a fresh DB (`tender_rev225`, alembic head 0019, Azure env unset): 203 passed (72 + 72 + 59 dots), 0 failed.
- With the one line reverted locally to `found = ex.merge_items(...)`, the new test fails:
  `AssertionError: assert ['2.1'] == ['1.1', '1.2', '2.1']`. The line was restored (`git checkout`) and the worktree is clean.
- Recorded results show the bug: T1 `extract:S04...:p0` holds only source pages [5, 6, 7], the last chunk of a 7-page pack. So the bug affects T1 as well as T2, as the diagnosis predicted for "earlier extraction runs".

## Correctness against the app path
- App (`app/tender/extract.py` `_extract`, lines 340-348): it concatenates every chunk's raw items for a document, then calls `merge_items(found)` once. That is a greedy, first-seen-wins pass in which each item is kept only if it does not match an item already kept.
- Harness, after the fix: for each chunk it calls `merge_items(new, found)`. Each new item is checked against `found` (earlier chunks' kept items) and against `kept` (this chunk's kept items so far). Kept items are appended in order. This is the same greedy pass over the same concatenated sequence, so the two paths give **identical output**. This includes in-chunk duplicates, which the app also drops.
- Overlap dedupe still works. The new test's page-5 `1.2`, which appears in both chunks, is dropped from chunk 2, and the chunk-1 copy wins, as in the app.
- Minor differences that do not change results:
  - The harness uses `model_dump()` and the app uses `model_dump(mode="json")`. Every `ExtractItem` field is a str, int, bool or None, so the output is identical.
  - The app runs per document. The harness runs per pack file, and the demo packs are single documents (`pack_loader` parses one file), so this is equivalent.
  - The app's DB-side `existing` filter (user rows that survive a re-run) has no harness counterpart, which is correct because the harness never writes rows.

## Does anything rely on the old behaviour?
No.
- `score.py` `score_extraction` is pure. It takes `{key, got}` and is called only from tests; `run.py` never imports it for extraction. The only `score` use in `run.py` is `retrieval_recall`.
- E1 (`extract_heldout`) uses the same `_extract`, so it gets the fix automatically. There is no `E1.jsonl` yet, so no scored extraction result is invalidated.
- Draft and claim-check items do not use `_extract`.

## Critical issues
None.

## Suggestions (non-blocking)
1. **Resume rule versus re-measuring.** `run.py:347` skips any item already in `results/<phase>.jsonl`. A live re-run of T2 (or T1) would therefore *skip* the 9 bad T2 extract rows and the 1 bad T1 row, and re-measure nothing. Before re-measuring, those rows need to be archived (for example under `results/archive/`) or the run needs a new phase or pass id. NEXT.md says "re-measure", but this step should be spelled out so the next shift does not spend money on a run that skips everything.
2. NEXT.md and the diagnosis mention only T2. `T1.jsonl` `extract:S04...:p0` (25 items, pages 5-7 only) is equally invalid and should be marked so.
3. The test could also assert parity with the app directly: `out["items"] == ex.merge_items(concat_of_chunk_outputs)`. That would catch any future drift between the two paths, not just this regression.
