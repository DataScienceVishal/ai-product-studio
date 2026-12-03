# T-312 slice 1 build: signer attestation of unsupported claims

Branch `p/sme-council-tender-drafting/T-312` (not merged). Decision: state/DECISIONS.md 2026-12-03T14:28Z run 8df0. ADR: ADR/0002-signer-attestation.md.

## What changed
- Table `claim_attestations` (migration 0020, model `ClaimAttestation`): tenant, pack, claim_id (no FK on purpose, a re-check replaces claim rows), draft, text_sha256, claim_span, signer, note (500), created_at, voided_at, voided_by. Composite tenant FKs to pack and draft; partial unique index = one active attestation per claim. Soft-void only. Added to the account export.
- `tender/gate.py`: `ATTESTATION_ENABLED` (env, default True, read at call time); `GateClaim.attested/claim_id/attestation_id`; `export_allowed` stops counting a claim only when verdict is exactly `unsupported` and attested; `drafts_digest(reqs, drafts, claims=())` appends ATTEST lines only when attestations count, so the digest with none equals the old value.
- `tender/export.py`: `effective_attestations` (non-voided, same claim span, claim unsupported, draft is latest, attested hash = stored hash = recomputed hash), `Rows.attestations`, loader sets `attested`; Word header adds "Signed as true without evidence by {email}: N sentence(s)" plus each sentence and its source note (only when there are any, so the old header is unchanged).
- `routes/tender.py`: `POST /api/packs/{id}/claims/{claim_id}/attest` (body note, draft_text_sha256), `DELETE /api/packs/{id}/attestations/{aid}` and `POST .../withdraw`. Owner only, rate limited, log line. Refusals: 403 forbidden, 404, 422 invalid_note, 409 claim_not_attestable / draft_not_latest / draft_changed / pack_locked / already_attested / already_withdrawn / attestation_disabled. Withdraw is allowed after sign-off (it only blocks more). Coverage read gains `attestations`, `attestable`, `attestation_enabled`; sign-off passes claims into the digest. Coverage now reads gate rows once (query count test still bounded).
- `tender/claimcheck.py` `pack_checked`: a `blocked` draft can make the pack `ready` when the gate (authoritative) has no blocking code, so attesting moves the pack drafting to ready.
- Docs: DESIGN.md 4.5 amendment and gate.py docstring (dated 2026-12-03 T-312), ADR 0002, EVAL.md amendment (demo bar now: invented claims surfaced 15/15, honest drafts <= 2 attestations median; old <= 3/15 honest-block bar retired for the demo).

## Tests
- New `app/backend/tests/test_tender_t312.py` (gate, routes, digest, export header, tenant isolation, rate limit, switch off, stale hash), migration test in `test_migrations.py`, model/account export tests extended.
- Command (venv from requirements-dev.txt + pytest-xdist, local Postgres 16): `cd app/backend && python -m pytest -q -n 4 -o addopts=""`
- Final result on the branch tree: **8723 passed, 1 skipped, 46 xfailed, 0 failed** (332 s). Head: afe754bf plus this note commit.

## Open risks for the reviewer
- Rubber-stamping is a product risk, not solved by code; note rules are a speed bump (ADR 0002).
- A re-check (same text) replaces claim rows, so attestations stop counting and must be redone (fail closed).
- `pack_checked` now accepts `blocked` drafts and relies on the gate; check it cannot mark a pack ready for any blocked draft the gate misses (gate and `blocking()` use the same verdict test).
- Withdraw on a signed pack leaves status `signed`; export is refused by the gate (digest_mismatch, claims_blocked) until the owner reopens.
- Frontend untouched: no UI to attest yet (slice 2). The eval invented-claim 15/15 must be re-measured on a fresh sealed set.
