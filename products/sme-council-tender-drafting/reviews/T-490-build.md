# T-490 slice 1 build note (branch p/sme-council-tender-drafting/T-490)

## Changed
- B-488-5: `export_blocked` 409 from `GET /api/packs/{id}/export` and `POST .../signoff` now has a plain-English `message` (no `pack_not_ready:` / `not_checked:` / `no_signoff:` / `not_signed:` prefixes, no raw status; repeats said once). Machine codes are in a new `codes` list in the error body (`AppError(extra=...)`, `gate.reasons_message`). Frontend does not read the codes, so no UI change. `export.build` no longer adds a `not_signed: the pack is '<status>'` reason.
- B-488-6: a pack with no claim check on any draft version now gets "No claim check has run yet. ..." instead of "The answers changed or the last claim check did not pass ..." (`gate._NEVER_CHECKED_TEXT`); otherwise unchanged.
- E2E: `tender_limits.cjs` (151 words: warning plus trim hint after save; 150: both gone; plain-message asserts), new `tender_signed_lockout.cjs` (two-tab sign-off then Save, lockout buttons), added to `scripts/e2e.sh`; `tender_refusal.cjs` asserts use `codes`. TESTPLAN rows U7 to U10.

## Tests
- Backend: new gate and export tests; 10 related files run on the final tree: 505 passed. The FULL backend suite (about 180 files) was started twice and did not finish inside the run's time budget (about 1 hour); not claimed green.
- Vitest 549 passed (17 files), tsc 0, build OK (no frontend source changed).
- E2E: full suite run on the first commit: all PASS except tender_limits (my test raced the editor close); fixed, tender_limits re-run alone PASS, tender_signed_lockout PASS in the full run. Not re-run as one full suite after the fix.
