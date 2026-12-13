# T-446 build note (frontend slice)

Branch p/sme-council-tender-drafting/T-446. Backend items (runner usage, comment, redundant assert) are a later slice.

Changes (app/frontend/src/pages/tender.tsx):
- (a) Removed FLAG_TEXT['pack_moved_on']. No row can carry it (a dropped run adds no rows) and its wording differed from the Alert. Unknown flags already fall back to flagText's generic underscore-to-space text, so no extra fallback entry was kept (review N2 allowed either).
- (b) The pack_moved_on checklist notice is hidden once any requirement has `drafted === true` (data already loaded by the checklist page, no new API).

Tests (tender.test.tsx): +2 (notice hidden when drafted; unknown pack_moved_on row flag shows plain fallback text). Existing T-439 R1 test still covers the notice being shown.

Results in app/frontend: npm test 428 passed (428); npx tsc --noEmit clean; npm run build OK.
