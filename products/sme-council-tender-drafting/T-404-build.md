# T-404 build note

Branch `p/sme-council-tender-drafting/T-404`. Follow-ups to the T-400 review (lows 2, 3, 5, nit 8) and the T-404 review (S1, S2, N1, N3). No merge to main.

## What changed
1. Low 2: the version cap now applies to AI drafts. `draft_handler` calls `enforce_version_cap` before the `author="ai"` save; if room cannot be made the task fails with code `too_many_versions` and saves nothing.
2. S1: new read-only `check_version_room` (shares `_cap_plan` with `enforce_version_cap`). The redraft endpoint returns 409 `too_many_versions` before queuing, and `draft_handler` checks again before `draft_answer`, so no tokens are spent on a save that would be refused. The post-draft enforce stays as the race backstop and reports tokens used.
3. Low 3 (decision: document): export records hold pack, sign-off and file hash only, no draft version, so only exported versions cannot be protected. An exported pack keeps all versions and can reach a permanent 409; recorded in `app/DATA.md` and the `_cap_plan` docstring. The 409 text no longer mentions support: "To keep working, copy your text into a new question or start a new pack." and says "not enough can be removed" (N3).
4. Low 5 (decision: document, not protect): a voided sign-off's `drafts_digest` may not be recomputable after pruning; nothing re-verifies one. In `app/DATA.md`.
5. S2 and frontend: `too_many_versions` gets plain text in `tender.tsx`; `failedTaskText` says "did not save a new draft". Vitest case updated (not run, no node_modules).
6. Nit 8: PUT-line comment tidied; unused `QUESTIONS` import removed.

## Tests (new, `tests/test_tender_caps_t253.py`)
- AI redraft prunes the oldest version like a user save.
- Redraft at a full attested cap: 409, no task queued, no model call.
- Task queued with room then cap filled: fails `too_many_versions`, 0 model calls.
- Backstop (early check disabled): fails `too_many_versions`, `input_tokens > 0`, still 3 versions.
- Exported-pack 409 text checked.

## Verification (Postgres 16 on port 5441, torn down after)
- Targeted: `test_tender_caps_t253.py`, `test_tender_draft*.py`, `test_tender_export.py`, `test_tender_t312.py`: 0 failures.
- Full backend on commit fd79a0d4: `pytest -p no:cacheprovider --junitxml=...` junit tests=13697, failures=0, errors=0, skipped=97 (incl. xfail), so 13600 passed.
- ruff: `draft.py` has 5 findings, none from this change; the test file keeps its fixture-redefinition F811 pattern.
