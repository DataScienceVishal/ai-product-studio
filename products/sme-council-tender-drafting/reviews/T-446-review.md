# T-446 review (frontend slice)

Branch `p/sme-council-tender-drafting/T-446` at 5b25a02a vs origin/main. Reviewer: reviewer agent.
Sources: reviews/T-439-review.md N2-N3 (this slice); T-440-review.md S1-S3 are the later backend slice.

## Summary
Two small changes in `app/frontend/src/pages/tender.tsx`:
- (a) `FLAG_TEXT['pack_moved_on']` removed (T-439 N2).
- (b) The checklist `pack_moved_on` notice is hidden once any listed requirement has `drafted === true` (T-439 N3).
Plus two tests in `tender.test.tsx`.

## Evidence
- `npm test`: 13 files, 428 passed (428).
- `npx tsc --noEmit`: clean (exit 0).
- `npm run build`: OK (index 330.14 kB, gzip 99.45 kB).

## Checks
1. **No real flag loses its text.** Row flags are only written in `app/backend/app/tender/extract.py`:
   `page_out_of_range`, `limit_mismatch` (check_item, :350-364), `text_truncated` (:482) and `note` (:484), where `note`
   is only ever `BACKSTOP_REACHED` or `CAP_REACHED` (:477). `PACK_MOVED_ON` is written only to `AITask.error_code`
   (:442), never to a row. So no row can carry `pack_moved_on`; if one ever did, `flagText` falls back to
   "pack moved on" (new test covers this). Safe to remove.
2. **Hiding rule is correct.** `drafted` comes from `GET /packs/{id}/requirements` (`routes/tender.py:415-418`),
   tenant-scoped, one query, already loaded by the page; no new API or N+1. The notice still shows when the pack moved
   on and nothing is drafted (`drafted` false or missing gives `hasDrafts` false), and the existing T-439 R1 test
   keeps covering that. Removed rows are excluded server-side, so a draft on a removed row cannot hide the notice.
3. Security/performance: no new endpoints, inputs or rendering of untrusted HTML. Nothing to flag.

## Critical issues
None.

## Suggestions (non-blocking)
- S1. The "notice shown" test (T-439 R1) uses `req()` with `drafted` absent, but the real API always sends
  `drafted: false`. Add `drafted: false` to that test (or a sibling) so the shown-path matches production data.
- S2. The new "hidden" test only asserts absence after a 50 ms wait. It would also pass if the status poll never
  resolved. A positive control in the same test (for example asserting the pack status/progress text rendered) would
  make it non-vacuous.
- S3. Partial drafting (one of many drafted) also hides the notice. That matches the N3 wording ("once drafting has
  produced answers") and is a product call; noted only so it is deliberate.

## Verdict
**PASS**
