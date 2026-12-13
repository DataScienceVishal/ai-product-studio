# T-444 review

Branch `p/sme-council-tender-drafting/T-444`, diffed against `main` (`git diff main...p/sme-council-tender-drafting/T-444`). Reviewer: reviewer agent, 2026-12-13.

## Verdict: CHANGES

The code changes are correct and all tests pass. One blocker before merge: two generated e2e output files were committed at the frontend root (see C1). Remove them and ignore them, then this is a PASS with no further review needed beyond confirming the two files are gone.

## Evidence (run on the exact branch tree, working tree clean)

- Frontend `npx vitest run`: 12 files, **376 passed**, 0 failed.
- `npx vitest run src/pages/tender.test.tsx -t "stops sending"` run 3 times: 1 passed each time (no flake seen).
- `npx tsc --noEmit`: exit 0, no output.
- Backend pytest on local Postgres 16, in a fresh venv from `requirements-dev.txt`: `tests/test_tender_ingest.py tests/test_tender_indic_evidence.py tests/test_tender_draft.py tests/test_tender_export.py tests/test_tender_claimcheck.py` came out as **210 passed** (dot count 72+72+66), 0 failed and 0 errors. `test_tender_ingest.py` is the only test file that exercises the `upload-failed` limiter path changed in `routes/tender.py`.
- `node --check app/tests/e2e/tender_first_user_timing.cjs`: ok.
- I did not re-run the full 13,703-test backend suite. The backend diff is a removed unused binding and a comment, so it cannot change behaviour.

## Critical issues

### C1. Generated e2e output committed: `app/frontend/first-user-timing.json` (519 lines) and `app/frontend/first-user-timing.png` (195 KB)
- **Why it matters:** these files are run output. `tender_first_user_timing.cjs:23` writes `first-user-timing.json` to the current directory by default, and line 213 writes a full-page screenshot next to it. Every run from `app/frontend` changes them, so diffs churn and binary blobs pile up on main. This copy is from the **clean** mode run (`"mode": "clean"`, 2 questions, `attest_clicked: 0`). It is not the demo-mode scenario the timing work is about, so anyone who finds it at the frontend root could be misled. No secrets or personal data were found in it (grep for `@`, password, token, secret and URLs found nothing).
- **Fix:** `git rm` both files from the branch. Then either add `first-user-timing.*` to `app/frontend/.gitignore`, or (better) change the script's default `OUT` to `test-results/first-user-timing.json`, which the root `.gitignore` already ignores. If the numbers are wanted as evidence, they are already summarised in `T-444-build.md`. A copy could go under `reviews/T-444-evidence/`, which already holds evidence for other tasks such as T-384.

## Checked and fine

- **e2e step 6** (`tender_first_user_timing.cjs:148-149`): it now waits for any POST to `/check`, then throws with the status and body if the status is not 202. `/packs/{pack_id}/check` is declared `status_code=202` (`routes/tender.py:625`), so a successful run behaves as before, and a 409 `drafting_incomplete` is now reported at once instead of hitting a 30 s timeout. It is correct.
- **Attest selector**: `getByLabel(/Where does this fact come from/i)` matches the `Field` label at `tender.tsx:1030`, and the vitest attest tests use the same label (`tender.test.tsx:1173`). As the build note says, the demo-mode run never reached this step from end to end. That is accepted, because it is the out-of-scope token-cap issue.
- **`routes/tender.py:298`**: the unused `err` is removed and the bare `raise` still re-raises. Same behaviour.
- **`ingest.py:48`**: comment only. The values are unchanged.
- **Uploader a11y** (`tender.tsx:724-727`): `aria-describedby="evidence-file-hint"` points to a real id. The status region is always in the DOM with `role="status"` and `aria-live="polite"`, and it is empty when nothing is chosen, which is the correct pattern for a live region to announce reliably. The new vitest test checks the hint link, the empty starting state, and the "1 file" and "3 files" wording.
- **Timer-free "stops sending" test**: it waits until the first upload handler has resolved, then runs 50 microtask turns. This is deterministic and does not depend on wall-clock time.

## Suggestions (non-blocking)

- S1. The "stops sending" test can still miss a regression if, after unmount, the queue's next send ever goes through a macrotask (for example a `setTimeout(0)` added between files). A comment noting that assumption, or a final `await new Promise(r => setTimeout(r, 0))` after the microtask loop, would make the test less fragile at almost no cost.
- S2. The builder's own observation: the pack still offers "Check the claims" while drafting is incomplete, and the server then returns 409. That is a small UX gap: disable the button, or explain why, when any question is undrafted. Put it on the board with the separate demo-mode cap task.
- S3. Consider making the script's screenshot path follow `E2E_TIMING_OUT`'s directory explicitly, and default both to `test-results/` (this is the same fix as C1).

## Re-check 1 (commit 46695866): PASS

- `git diff 968759f2..46695866` changes 3 files: it deletes `app/frontend/first-user-timing.json` and `app/frontend/first-user-timing.png`, and edits `app/tests/e2e/tender_first_user_timing.cjs` (+3/-2). Nothing else changed since this review. No other product code was touched, so the earlier vitest, tsc and pytest results still apply.
- In the script, the default `OUT` is now `test-results/first-user-timing.json`, and `fs.mkdirSync(path.dirname(path.resolve(OUT)), { recursive: true })` creates the folder before anything is written. The screenshot path comes from `OUT`, so the screenshot now goes to the same folder.
- `node --check` passes. `git check-ignore -v app/frontend/test-results/first-user-timing.json` shows it is ignored by `.gitignore:29:test-results/`. `git ls-files | grep first-user-timing` lists only the script itself.
- C1 is resolved. **Verdict: PASS.** Suggestions S1 and S2 are still open, and neither blocks the merge.
