# T-490 slice 1 review (branch p/sme-council-tender-drafting/T-490, code head e86b336d)

Reviewer: reviewer agent. Scope: B-488-5 (plain `export_blocked` 409 message plus `codes`), B-488-6 (never-checked wording), e2e U7-U10. B-488-3/4 not in scope.

## Verdict: PASS

No critical or high findings. Merge after the two open items in NEXT-T-490.md (full backend suite, full e2e after e0ad0304) are green; this review did not run them.

## Summary
- `AppError` gains an optional `extra` dict that is merged into the JSON error body (`errors.py:21-25, 76`). Default `{}`, so every other error keeps its exact shape.
- Sign-off (`routes/tender.py:849-850`) and export (`routes/tender.py:973-974`) 409s now carry `message` from `gate.reasons_message` (code prefixes stripped, each sentence capitalised and ended with a full stop, repeats dropped) and `codes` = sorted `gate.reason_codes(reasons)`. `error` stays `export_blocked`, so anything that branches on `error` behaves as before.
- `export.build` no longer adds `not_signed: the pack is '<status>'` (it printed the internal status). It adds the standard `no_signoff` reason instead. Repeats are removed in the message (the `seen` list) and in `codes` (a set).
- B-488-6 (`gate.py:226-229`): `never = not any(d.check_sha256 is not None for d in drafts)`. `drafts` holds every version (`export.load_rows` loads all Draft rows of the pack's requirements), so "a check ran on an earlier version, then the answer was edited" still gets the "did not pass" text. `store_check` sets `check_sha256` for blocked results too, so a failed check is not reported as "never checked".

## Client check (old message prefixes / raw codes)
- `grep -rnE "no_signoff|not_signed|pack_not_ready|not_checked|claims_blocked|evidence_removed|export_blocked|Export is blocked|Sign-off is not possible" frontend/src tests`: the frontend source never parses the 409 `message`. `tender.tsx:778` only displays `errorText(err)`. `tender.tsx:1498` and `reasonCode` read the coverage endpoint's `export.reasons` list, which this slice does not change. `tests/e2e/tender_export.cjs:112` also reads coverage `reasons`, which are unchanged.
- E2E: `tender_refusal.cjs` and `tender_limits.cjs` were moved to `codes`. No other e2e file matches the old message.
- Backend: `grep -rnE '\["message"\]' tests` leaves only `test_tender_caps_t253.py:514`, which is a different error (`exported` lock) and is unaffected. `ExportRefused` reasons are used only by the export route.
- Backward compatibility: `error`, the status code and `request_id` are unchanged. `codes` is a new field. Only the wording of `message` changed, and no client depends on it.

## Findings
| # | Severity | Where | Finding | Fix |
|---|---|---|---|---|
| 1 | Low | `errors.py:76` | `body(...) \| exc.extra` lets `extra` overwrite `error`, `message` or `request_id` if a future caller passes those keys. | Merge as `exc.extra \| body(...)`, or assert that the keys don't overlap. |
| 2 | Low | `frontend/src/pages/tender.test.tsx:796-799, 852-857` | The fixtures still mock the old 409 shape (`"Export is blocked: evidence_removed"`). They pass because the UI only displays `message`, but they now document a contract the server no longer sends. | Update them to the plain message plus `codes` in a later slice. |
| 3 | Low | `tests/test_tender_export.py:306-319` | The comment says "edited after reopen", but the test clears `check_sha256` on every version, so it is the never-checked case. It also does not assert the B-488-6 sentence at the API level. Unit coverage of B-488-6 is in `test_tender_gate.py:167-177`. | Add `assert "No claim check has run yet." in j["message"]` and fix the comment. |
| 4 | Info | `gate.py:228` | `drafts` includes drafts of unconfirmed or non-question requirements, and old versions may be pruned by the version cap. Either can tip the never/failed choice the other way. Both texts tell the user to check the claims, so the effect is cosmetic. | None needed. |
| 5 | Info | `tests/e2e/tender_signed_lockout.cjs` | The U9 API side (PUT 409 `pack_locked`) is covered by backend tests (`test_tender_review.py`, `test_tender_t312.py` match `pack_locked`), not this e2e. TESTPLAN U9 says this. | None. |

There are no secrets or personal data in the diff. The e2e names are fictional ("Alex Reviewer", "Lockout Grounds Ltd").

## Evidence
- Worktree `/tmp/rev490` at aa41127b. Own venv at `/tmp/rev490-venv`. Postgres 16 cluster was already online (not started by me, so not stopped). DB `rev490_test`.
- `pytest tests/test_tender_gate.py tests/test_tender_export.py tests/test_tender_review.py` passed, all green.
- 18 related files: `test_account_export_stream_t401, test_hardening, test_team, test_tenancy, test_tender_bughunt_t249, test_tender_bughunt_t468, test_tender_caps_t253, test_tender_export, test_tender_gate, test_tender_model, test_tender_review, test_tender_t199, test_tender_t254, test_tender_t312, test_tender_t313b, test_tender_t397, test_t396b_db_outage, test_auth`: **475 passed** in 296s, 0 failed.
- `node --check` passes on `tender_limits.cjs`, `tender_signed_lockout.cjs` and `tender_refusal.cjs`. The selectors they rely on (`over-limit-warning`, `over-limit-hint`, `lost-edit`, "This pack was signed off elsewhere.") exist in `frontend/src/pages/tender.tsx`.
- Frontend source is unchanged in this diff, so vitest and tsc were not re-run. The build note reports vitest 549 passed and tsc 0.
- Not run here: the full backend suite and the full e2e suite. Both must be green before merge (NEXT-T-490.md items 1 and 2).
