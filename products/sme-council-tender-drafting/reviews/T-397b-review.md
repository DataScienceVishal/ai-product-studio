# T-397b review: B-5 final-write retry, slow-task message, B-8 wrapping, grapheme-safe cuts

Branch `p/sme-council-tender-drafting/T-397b` @ 28667b30 vs `origin/main`. Reviewer gate, 2026-12-11.

## Verdict: CHANGES

One medium UI regression (global `overflow-wrap: anywhere` breaks ordinary words mid-word in the Coverage table, visible in the builder's own screenshot). Fix is a single line. The backend part (B-5) is correct and can stay as it is.

## Summary

- **B-5 `_finish_retrying`** (`app/backend/app/tender/runner.py:117-132`): correct. The retried UPDATE is fenced on `(tenant_id, id, attempts, status='running')` and adds tokens in SQL (`input_tokens + tin`) in the same statement that moves status off `running`. So a write that commits but looks failed (lost ack) makes every later retry match 0 rows. Tokens are never added twice and the task is never finished twice. The test `test_b5_a_write_that_landed_but_looked_failed_adds_tokens_once` checks this against real Postgres. Only `SQLAlchemyError` is caught, so a non-DB error still reaches `Runner._loop`'s handler and gets logged. Worst-case block per task is 45 s of sleep plus 7 connection attempts (pool_timeout 10 s), so about 2 min. That is well inside the default 600 s lease, and one worker thread stalls only while the DB is down anyway.
- **Slow-task message**: `task_out` now returns `updated_at`. It is tz-aware, and `onupdate=utcnow` fires on the Core UPDATEs used by claim and heartbeat. `isSlowTask` only fires on `running` tasks with more than 5 min of silence, and the 15 s ticker is cleared when the pack is no longer busy. Fine.
- **Grapheme cuts**: `cutText` uses `Intl.Segmenter` and falls back to code points. `safe_cut` covers combining marks, ZWJ/ZWNJ, variation selectors, skin tones and regional-indicator pairs (I checked the parity logic). It is only used for display labels and cannot change reason codes, which `test_question_text_never_changes_reason_codes` pins.
- **e2e `tender_layout.cjs`**: real 375 px checks of scrollWidth against innerWidth on 4 pages, and it is wired into `scripts/e2e.sh`. Good.

## Findings

### M1 (medium, blocking): global `overflow-wrap: anywhere` splits normal words in table cells
`app/frontend/src/index.css:5` sets `body { overflow-wrap: anywhere; }`. Unlike `break-word`, `anywhere` lowers the **min-content** width of every element. Auto-layout tables therefore shrink their columns and break ordinary words mid-word instead of scrolling inside their region (the T-396 B-1 design). The builder's own evidence `reviews/T-397b-coverage-375.png` shows the Coverage header "Answered" rendered as "Answ / ered" and "Confirmed" as "Conf / irmed". The same will happen in any narrow flex or table cell across the app. This is a visible regression on the main demo page.
**Fix:** use `body { overflow-wrap: break-word; }` globally. It still wraps long unbroken strings once they overflow, without changing min-content. Keep the targeted `wrap-anywhere` utilities already added on the flex children (tenant name, titles, filenames), where shrinking is needed. Optionally add `[overflow-wrap:normal]` on the Coverage `<table>`. Re-run `tender_layout.cjs` and look at the screenshot again.

### L1 (low): `safe_cut` misses some clusters
`app/backend/app/tender/gate.py:79-98`.
- Devanagari conjuncts (virama + consonant, Unicode 15.1 InCB) are split. `safe_cut("a"*49 + "क्ष", 51)` gives `…क्`, ending in a dangling halant.
- Emoji tag sequences (England/Scotland flags) lose their tags and show as a plain black flag.
Both are cosmetic and only affect labels. Document the gap in the docstring, or extend `glued()` to treat `prev` with category Mn virama followed by a letter as joined, and U+E0020-E007F as glued.

### L2 (low): retries also cover deterministic DB errors
`runner.py:125` catches every `SQLAlchemyError`, including `DataError`/`IntegrityError`, which will never succeed. It wastes about 45 s of one worker, which is harmless. Narrowing to `OperationalError`/`InterfaceError`/`DBAPIError` with `connection_invalidated` would be more precise.

### L3 (low): misleading log after a landed-but-unacknowledged write
When the retry finds the row already finished, `_finish` logs "ai task result dropped: lease lost". In that case the result was actually kept. Consider passing a flag so the retry path logs "already finished" instead.

### L4 (low): lease shorter than the backoff
`ai_task_lease_seconds` allows `ge=30`, but the backoff totals 45 s or more. With a lease under about 60 s, another worker can take the task over during the backoff and run the model a second time. The default 600 s is safe. Consider asserting `sum(FINAL_WRITE_BACKOFF)` is less than the lease at Runner start, or raising the config floor.

### L5 (low): client clock skew
`isSlowTask` compares the server's `updated_at` with the browser's `Date.now()`. A client clock more than 5 min fast shows the message straight away. Acceptable. The server could return `now` in the status payload if this ever matters.

## Evidence

- `cd app/backend && python -m pytest -q tests/test_tender_t397b.py` gave 14 passed.
- `TEST_DATABASE_URL=...tender_test python -m pytest -q tests/test_tender_ai.py tests/test_tender_gate.py tests/test_tender_t397b.py -rA` gave 61 PASSED, 0 failed (includes the 4 `test_b5_*` against Postgres).
- `pytest tests/test_tender_extract.py -k updated_at` gave 1 passed.
- `cd app/frontend && npx vitest run` gave 11 files, 332 passed. `npx tsc -b` was clean.
- Full backend suite and e2e not run by the reviewer (a parallel full run was in progress). I read the screenshot evidence directly.
- Manual probes: `safe_cut` on an England-flag tag sequence and on a Devanagari conjunct (L1 above).

## Re-check 1 (fix commit e6a299c4)

### Verdict: PASS

M1 is fixed. Low findings L1 to L5 stay open as a follow-up task; none blocks the merge.

- `app/frontend/src/index.css:5` now sets `body { overflow-wrap: break-word; }`. This wraps an unbroken string only once it overflows, and it does not lower min-content, so table columns no longer shrink into mid-word breaks.
- `tender.t397b.test.tsx:72-75` asserts `break-word` on body and fails if `anywhere` comes back. That pins the regression.
- B-8 long strings are still covered by the targeted Tailwind v4 `wrap-anywhere` class on every element that holds a user-supplied name: tenant name (`App.tsx:176`), page heading (`tender.tsx:123`), pack list title/buyer cell (`tender.tsx:256`), pack buyer line (`:339`), pack document filenames (`:344`), and Evidence filenames (`:641`). Unit tests check the class on the pack link parent and cell (`tender.t397b.test.tsx:82,90`).
- Screenshot `reviews/T-397b-coverage-375.png` (regenerated): the Coverage headers "Answered" and "Confirmed" and the cell values "Confirmed" render whole. The table still scrolls inside its own region (the "Words" column is clipped at the region edge, which is the T-396 B-1 design). The 110-character company name in the header wraps without widening the page.
- `cd app/frontend && npx vitest run` gave 332 passed (332). `npx tsc -b` exit 0.
- Reviewer re-ran `PYTHON=$(which python3) E2E_API_PORT=8021 E2E_WEB_PORT=4191 bash scripts/e2e.sh` with rc=0 and 7 x E2E PASS, including "tender layout at 375px". That scenario checks scrollWidth <= innerWidth at 375 px for a 110-character company name, a 240-character filename, a pack title and buyer of 190 characters each (list and pack pages), and the Coverage page.
- Full backend suite not run by the reviewer (a parallel run was in progress). The fix touches only CSS and a frontend test.
