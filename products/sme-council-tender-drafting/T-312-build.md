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

## Fix round 1 (reviewer C1, C2, S2, S4; security S1, S2, S3)

Code head for this round: 199b0905 (fix) plus the note commit that carries the final head sha below. Full-suite counts are in the last line of this section.

### What changed
- **C1 (reviewer, High):** `export.effective_attestations` now takes the requirements and keeps an attestation only when its draft is the latest draft of a requirement with `status == "confirmed"` and `kind == "question"`, the set the gate and the export body use. `gate.drafts_digest` builds its ATTEST lines from the same set. Remove Q1 or change it to `mandatory` after attesting it: the header counts only Q2's attestation and never quotes Q1 (route tests for both).
- **C2:** new tests for every guard the review listed (loader span, both hash checks, verdict, tenant filter; route requirement status/kind; withdraw pack filter; `pack_checked` flag branch; re-check of the same text after attesting).
- **S1 (security):** `delete_pack` counts any `claim_attestations` row for the pack, withdrawn ones included, as audit history: only the owner may delete such a pack (members get 403). The owner can.
- **S2 (security, reviewer S2):** `attest_note` refuses Unicode categories Cf, Zl and Zp plus control characters. The 12-character minimum counts visible characters (not whitespace, not the filler characters in `textsafe._FILLERS`). The 500 maximum stays on the stored length.
- **S3 (security):** `gate._env_flag` fails closed. Unset gives the default (True for `ATTESTATION_ENABLED`). Only `1/true/yes/on` (trimmed, any case) enable. Any other set value disables, and an unrecognised one (not `0/false/no/off`) logs one warning per variable.
- **Reviewer S4:** the coverage read's `attestable` is `[]` when the flag is off.

### Tests
`tests/test_tender_t312.py`: 95 tests; new groups cover the above, including parametrised note strings for zero-width padding, RLO/PDF bidi controls, U+2028, U+2029, BOM, word joiner, ZWJ, spaced-out short notes, and env values `1 true TRUE " Yes " on 0 false no off "" disable disabled n y enabled 2 tru`.

### Mutation check (each guard removed locally in the worktree, `test_tender_t312.py` run, guard restored; tree verified clean after)
| Guard removed | Result |
|---|---|
| loader `c.span != a.claim_span` | killed (1 failed) |
| loader `a.text_sha256 != d.text_sha256` | killed (1) |
| loader `d.text_sha256 != gate.sha(d.text)` | killed (1) |
| loader `c.verdict != "unsupported"` | killed (1) |
| loader `ClaimAttestation.tenant_id == tenant_id` | killed (1) |
| loader confirmed-question filter (C1) | killed (2) |
| digest confirmed-question filter (C1) | killed (1) |
| route `req.status != "confirmed" or req.kind != "question"` | killed (2) |
| withdraw `ClaimAttestation.pack_id == pack_id` | killed (1) |
| `pack_checked` ATTESTATION_ENABLED branch | killed (1) |
| `delete_pack` attestation audit count | killed (2) |
| note Cf/Zl/Zp refusal | killed (7) |
| note visible-character count | killed (1) |
| flag fail-closed parse | killed (8) |
| `attestable` empty when flag off | killed (1) |

Notes on how two of the formerly surviving mutants are now killed: the tenant filter test calls `effective_attestations` with a random tenant id and the real pack id (the composite FK stops a cross-tenant row, so the test reaches the guard that way); the `pack_checked` branch test sets a draft to `blocked` with every claim fine and flag off, since with the flag off the gate would otherwise block any unsupported claim and mask the branch.

### Follow-ups left for later (not in this round)
- Reviewer S1: move attestation sentences and notes out of the repeating Word header into a disclosure section.
- Reviewer S3 and security S4: void superseded attestation rows on re-check or new draft version with a reason, or list them as `stale` in the coverage read.
- Reviewer S5: status after the flag is turned off (a `ready` pack stays `ready`); document in the ADR revert steps or re-judge lazily.
- Reviewer S6: record in the ADR that an attestation by a removed signer still counting is intended.
- Reviewer S7: slice 2 UI should warn that a re-check invalidates N attestations.
- Security S5: move the flush inside the `try` in `attest_claim`.

### Full suite, fix round 1
Run on the exact code tree 199b0905 (the later commit on the branch only adds this note), from `app/backend`: `python -m pytest -q -n 4 -o addopts=""`, local Postgres 16, venv from requirements-dev.txt plus pytest-xdist: **8772 passed, 1 skipped, 46 xfailed, 0 failed** (379 s). Before this round: 8723 passed (49 new tests).
