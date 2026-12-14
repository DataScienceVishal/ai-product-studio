# T-314b build note (frontend only)

Changed: `app/frontend/src/pages/tender.tsx`, `legal.tsx`, tests in `tender.test.tsx` and `App.test.tsx`.

- R-S1: on 404/409 the attestations card shows a card-level alert (`attest-card-error`) that survives the reload, even if the card ends up empty. `draft_changed`/`draft_not_latest` use "The draft changed while you were attesting. The list below is up to date; attest again if needed."; other 404/409 show the server text plus "The list below is up to date." The two identical 404/409 strings in `fail()` are merged. 403/422 stay on the claim.
- S7: `confirmRedo(n, what)` (window.confirm, only when n > 0): "N attestation(s) will need redoing after this re-check/redraft. Continue?" Wired to Check the claims (draft page and pack page, pack-wide count) and Redraft (draft page, count for that answer only). Count comes from the coverage read the page already loads quietly; if that read failed or has not loaded yet the count is 0 and no prompt shows.
- Privacy DRAFT paragraph: added "(or says the account has since been removed)" and one sentence on the export appendix (evidence file names, quoted passages, may name staff).
- Tests: R-S1 x3, S7 x3 (+ draft claims table bdi), opinion list bdi, privacy regexes, positive PREVIOUSLY_ATTESTED match. Old 409 test case changed to claim_not_attestable.

Results: vitest 467 pass (was 457), tsc -b clean. With source stashed, 6 tests fail (R-S1, S7, privacy); the bdi tests and the PREVIOUSLY_ATTESTED match are coverage-only additions and pass on old code by design.

Not done: "Draft the answers" (pack page step 1) has no warning (unclear whether it voids existing attestations; needs backend confirmation). Pack-page warning counts only what the quiet coverage read returned.

## Review fixes (C1, C2)
- C1: a re-check voids no attestation, so both Check the claims buttons no longer prompt; the Redraft prompt stays. Test changed to expect no prompt.
- C2: ATTEST_WARNING and the Help answer now say editing or redrafting cancels an attestation (not re-running the check). Test pins the new wording.
