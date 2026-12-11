# T-397b build: B-5, B-8 and the T-396 nits

Branch `p/sme-council-tender-drafting/T-397b` (not merged; no state/ files touched).

## What changed
- **B-5 backend.** `app/backend/app/tender/runner.py`: new `_finish_retrying` (after `_finish`) and `FINAL_WRITE_BACKOFF = (1,2,4,8,12,18)` (about 45 s). `run_one` uses it for every final write. It retries only on `SQLAlchemyError`. The UPDATE is fenced on (attempts, status=running), so a write that actually landed makes a retry a no-op: tokens are never added twice and a task is never finished twice. If every try fails the task stays `running` and the existing lease takeover applies (attempts cap unchanged).
- **B-5 API/UI.** `routes/tender.py` `task_out` adds `updated_at` (last claim or heartbeat). `frontend/src/pages/tender.tsx`: `ProgressLine` shows "This is taking longer than usual; it will retry automatically." when a running task has had no heartbeat for 5 minutes (`SLOW_TASK_MS`), re-evaluated every 15 s.
- **B-8.** `frontend/src/index.css`: `body { overflow-wrap: anywhere }` (inherited by all text, table cells included). `wrap-anywhere`/`min-w-0` on the page title h1, pack list item, pack buyer line, evidence filename rows, and the header company name (`App.tsx`).
- **T-396 nits.** `gate.py`: `safe_cut` (does not split combining marks, ZWJ sequences, skin tones, variation selectors or flags) used by `qlabel`. `tender.tsx`: `cutText` (Intl.Segmenter, falls back to `Array.from`) replaces `text.slice(0, 90)` in the Coverage table. Late `/me` reply tests added. Reason-code invariance test added.
- New e2e scenario `app/tests/e2e/tender_layout.cjs` (added to `scripts/e2e.sh`). Screenshot: `reviews/T-397b-coverage-375.png`. `app/README.md` vitest count 203/7 files to 332/11 files.

## Tests, and whether each failed before the fix
- B-5 backend: 4 tests `test_b5_*` in `tests/test_tender_ai.py` (final write fails twice then succeeds: done, attempts 1, tokens once; failed-task path; all tries fail: stays running; write landed but looked failed: tokens once). Failed before (no retry, `FINAL_WRITE_BACKOFF` missing); pass after. Also `test_status_tasks_carry_updated_at...` in `test_tender_extract.py` (failed before: no key).
- B-5 UI: 3 vitest in `pages/tender.t397b.test.tsx` (slow shows, fresh does not, appears by itself over time). Failed before (no message).
- B-8: vitest checks the CSS rule and the classes; the real check is `tender_layout.cjs` at 375px. Before the fix it failed: "page is 1208px wide in a 375px window" (company name). After: PASS (company name, 236-char filename, 190-char title/buyer, Coverage page).
- Grapheme cut: backend `test_tender_t397b.py` (failed before: `safe_cut` import error) and vitest `cutText`.
- Late `/me` after sign-out: 2 vitest in `App.test.tsx`. Mutation check: removing the `signedOutAt` guard in `refresh` fails the SESSION_ENDED test. The focus-refetch test passes by its existing `prev ?` guard; it is a lock-in, not a fix, so it did not fail before.
- `:` `;` `"` in question text: `test_question_text_never_changes_reason_codes` (5 cases). Passes before too: the invariant held by construction; this pins it.

## Commands and counts
- `cd app/frontend && npx vitest run`: 11 files, 332 passed (was 322 on main). `npx tsc -b`: clean. `npm run build` ok; `check_built_html.py dist/index.html` ok.
- `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test python -m pytest tests/test_tender_ai.py test_tender_t397b.py test_tender_t396.py test_tender_gate.py test_tender_t312.py test_tender_caps_t253.py test_tender_extract.py test_tender_t397.py test_tender_review.py test_tender_export.py test_tender_run_m3.py`: 374 passed, 0 failed, 0 errors (junit).
- e2e: local servers (fake AI, Postgres 16), `node tests/e2e/tender_layout.cjs`: PASS.
- CI runs no ruff or lint step; none run.

## Not done
- Full 13.5k backend suite and the other e2e scenarios not run here; the alembic/db-setup/pip-audit CI steps not run. No migration was added.
- Slow-task threshold is a guess (5 min of silence). A genuinely slow single model call (up to 180 s) stays below it.
- Unverified: the real outage repro of B-5 against a stopped Postgres; covered by simulated failure only.

## Fix for review M1 (run d31a)
- `app/frontend/src/index.css`: body `overflow-wrap: break-word` (was `anywhere`), so ordinary words in table cells stay whole; the targeted `wrap-anywhere` classes still shrink names, titles and filenames.
- `tender.t397b.test.tsx`: the CSS test now asserts break-word and that `anywhere` is not on body.
- vitest 332/332, `tsc -b` clean; `scripts/e2e.sh` (Postgres 16, fake AI): rc=0, 7 x "E2E PASS" incl. "tender layout at 375px". Screenshot regenerated: `reviews/T-397b-coverage-375.png` shows "Answered" and "Confirmed" unsplit.
