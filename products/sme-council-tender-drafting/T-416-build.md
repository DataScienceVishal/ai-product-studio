# T-416 / T-417 build note

T-416: download helpers (apiJsonDownload, apiDownload) and api() now treat a JSON `null` (or bare number/string) error body as an empty body. Result is ApiError(status, "error", "Something went wrong.") instead of a TypeError reported as a network error. New vitest in api.test.ts.

T-417: backend FIELD_LABELS lacked email, password, text, word_limit, name; added (label text unchanged in behaviour). New backend/tests/test_field_labels_t417.py parses frontend/src/api.ts and asserts equality.

Results on the pushed tree:
- Frontend vitest: 12 files, 351 tests passed
- tsc --noEmit: clean
- npm run build: ok
- Backend pytest -q -x: 12748 passed, 65 skipped, 0 failed (counted from progress dots; the -q summary line was not printed)
