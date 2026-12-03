# T-312 security and privacy gate: signer attestation of `unsupported` claims

- Diff: `git diff main...origin/p/sme-council-tender-drafting/T-312` (code head `bac2e5ce`; `cbf3cb33` only adds a board line)
- Reviewer: security agent, 2026-12-03
- Read: ADR/0002-signer-attestation.md, T-312-build.md, routes/tender.py (attest, withdraw, coverage, sign-off, export, delete_pack),
  tender/gate.py, tender/export.py, tender/claimcheck.py `pack_checked`, tender_models.py, migration 0020, tender_export.py,
  routes/account.py, main.py CsrfGuard, deps.py.
- Ran: `tests/test_tender_t312.py tests/test_migrations.py tests/test_tender_model.py` on the branch: **71 passed**, local Postgres 16,
  Python 3.11, venv from requirements-dev.txt. I also ran probe tests in a detached scratch worktree, never committed: member
  pack delete, unicode notes, a lone surrogate, XML markup in the note through to the docx, account export and delete, and
  kill-switch parsing.
- `pip-audit -r requirements.txt`: no known vulnerabilities. No dependency changes. `git grep` over the diff for keys, tokens and passwords: nothing.

## Verdict: PASS (no blocking findings; three low follow-ups)

The gate exception is narrow, and it fails closed. The routes are owner-only and tenant-scoped. They are CSRF-covered and
rate limited, and they serialise on the pack lock. I found no path that exports a contradicted, unchecked, unknown-verdict or
not-checked claim.

## Section results

| Section | Result | Evidence |
|---|---|---|
| Authn / CSRF | PASS | New routes are POST and DELETE under `/api/`, so the global `CsrfGuard` covers them (main.py:37 `UNSAFE_METHODS` includes DELETE). The auth cookie is read by `current`. |
| Authz (owner-only) | PASS | `Depends(owner)` on all three routes (tender.py ~768, 834, 841). Test `test_member_gets_403_and_nothing_is_written` checks that a member gets 403 on attest, DELETE and POST-withdraw, and that no row is written or voided. |
| Cross-tenant IDOR | PASS | Pack: `get_scoped` gives 404. Claim: `get_scoped(_Claim, tenant)` gives 404, and then `req.pack_id != pack_id` gives 404, so the claim must belong to this pack (`test_tenant_isolation` covers another tenant, own-pack plus foreign claim, and a same-tenant other pack). Withdraw: `scoped(ClaimAttestation, tenant).where(id, pack_id)`. Signer emails in `effective_attestations` are filtered by `User.tenant_id`. The FKs are composite `(tenant_id, pack_id)` and `(tenant_id, draft_id)`, so the database cannot hold a cross-tenant row. |
| Rate limit | PASS | `_rate(request, me, "attest")` is a per-tenant bucket shared by attest and withdraw, at `tender_heavy_reads_per_minute` (default 60). `test_attest_rate_limit` checks it. |
| Input validation (note) | PASS with S2 | Pydantic caps the note at 2000. `attest_note` trims it, refuses C0 and DEL (`LINE_BAD`), and requires 12..500 characters and at least 3 letters. The DB column is `String(500)`. A lone surrogate gets 422 (probe). XML markup in the note (`</w:t><w:t>& "x"`) is escaped by python-docx, and the header renders it literally (probe P3). `clean()` strips U+FFFE. The coverage JSON is serialised by FastAPI, so nothing can be injected there. There is no UI yet (slice 2). React's default escaping must be kept: no `dangerouslySetInnerHTML` on `note` or `span`. |
| Gate bypass | PASS | `counts_as_attested` needs the flag, `attested` and `verdict == "unsupported"` exactly (tests cover `contradicted`, `unchecked`, `opinion`, `""`, `Unsupported` and `weird`). The loader sets `attested` only when the attestation is non-voided, the claim row and span match, the claim is `unsupported`, the draft is the latest, and the attested hash, stored hash and recomputed hash are equal. `not_checked`, `bad_citation`, `evidence_removed`, `over_limit` and `missing_draft` are judged separately and still block (`test_attestation_does_not_hide_other_faults`). Export calls `_export.build`, which re-runs the gate on the same `Rows` snapshot it renders, under the pack lock. |
| `pack_checked` accepting `blocked` drafts | PASS | It now accepts `blocked` drafts, but it then calls `export_check`, and `BLOCKING_CODES` (gate.py:38) includes `claims_blocked`. So a blocked draft with any claim that is not attested-unsupported keeps the pack in `drafting`. It falls back to `checked_ok` only when the switch is off. |
| Races | PASS | Attest, withdraw, sign-off, reopen and export all take `_lock_pack` (FOR UPDATE), so they serialise. A double attest is caught by the count check under the lock, backed by the partial unique index plus the `IntegrityError` handler. If a sign-off commits first, attest sees `signed` and returns `pack_locked`. A re-check replaces claim rows (new UUIDs), so a concurrent attestation matches no claim and counts for nothing (fail closed). Attest needs `check_sha256 == text_sha256`, and the worker only checks drafts where they differ. Withdraw after sign-off changes the digest, and the gate then refuses export (`test_withdraw_after_signoff_gives_digest_mismatch`). |
| Kill switch | PASS with S3 | No request path can change it. It is read from the environment at import, and the switch, digest, loader, gate and routes all consult `gate.ATTESTATION_ENABLED`. Turning it off after a sign-off with attestations gives `digest_mismatch` plus `claims_blocked` (fails closed). Withdraw still works when it is off (it can only add blocks). |
| Audit logging | PASS | The log lines carry ids only (pack, claim, attestation, user). There is no note, email or span in the logs. |
| Secrets | PASS | None in the diff. |
| Privacy (export / deletion) | PASS with S1 | `claim_attestations` is in `tender_export` `_TABLES` (probe P5: the rows appear in `/api/account/export`). Tenant delete cascades through `tenant_id` (probe: 204, 0 rows left). Pack delete cascades. `signer_user_id` and `voided_by` are `SET NULL` when a member is deleted. The signer email in the buyer-facing docx follows the existing sign-off header pattern. The privacy notice draft should say that the attesting owner's email and their free-text notes go into the exported file. |

## Findings

### S1 (low): a member can delete an unsigned pack that carries the owner's attestations, which wipes the audit rows
`delete_pack` (routes/tender.py:93-115) lets any member delete a pack with no sign-off or export record. Attestations cascade
with the pack (`fk_claim_attestations_pack ... ondelete=CASCADE`). Probe P1: the owner attests, a member runs `DELETE /api/packs/{id}`,
gets 204, and the `claim_attestations` count goes from 1 to 0. ADR 0002 makes attestation an owner-level, audited act, and the
T-254 L5 rule already reserves "delete a pack with audit rows" for the owner. There is no external harm yet: no signed file left
the app, and the drafts go with the pack. But a member can silently erase a record of what the owner signed as true.
Fix: add `or db.scalar(select(func.count()).select_from(ClaimAttestation).where(tenant, pack_id))` (voided rows too) to the
`audited` test in `delete_pack`, and add a test.

### S2 (low): the note accepts invisible and bidi format characters, so the content rule can be padded and the note reordered in the buyer's file
`attest_note` (routes/tender.py:617-624) refuses only `[\x00-\x1f\x7f]`. All of these returned 201 (probe P2):
- `"abc" + 9 x U+200B`: shows as "abc", but passes the 12-character rule.
- `"Payroll ‮export 2026 fake‬ ok"`: an RTL override. It reaches the docx header unchanged (P3), so Word shows the note's
  text reversed or reordered. The effect stays inside the note's own paragraph: the "Signed as true without evidence by
  {email}" line is a separate paragraph and is not affected.
- U+2028 (line separator) and U+FEFF (BOM): these get around the "one line" rule.

The owner is the only writer, and the ADR already calls the note rule a speed bump. But this is the buyer-facing disclosure, so it
should not be spoofable. Fix: refuse characters in Unicode categories Cf, Zl and Zp (or at least U+200B-U+200F,
U+202A-U+202E, U+2060-U+2069, U+FEFF, U+2028, U+2029), and apply the 12..500 length rule to visible characters only. Add
these four strings to `test_note_validation`.

### S3 (low): the kill switch fails open on unrecognised values
`gate._env_flag` (gate.py ~23) treats any value outside `0/false/no/off/""` as enabled. Probe P6: `ATTESTATION_ENABLED=disable`,
`disabled` and `n` all leave attestation **on**. An operator who reaches for the switch in an incident can believe it is off when
it is not. Fix: accept an explicit true or false set, and fail closed (disabled) or refuse to start on any other value. Log the
effective value at startup.

### S4 (info): attestations orphaned by a re-check stay `voided_at IS NULL`
After an edit and re-check, the old row no longer counts (correct), but it still looks active in the table and in the account
export. The number of rows is bounded by AI-limited re-checks, so this is not a DoS. For audit clarity, consider voiding the row
(`voided_by` NULL, plus a reason) when `store_check` replaces the claim rows, or document that "active" means
"`voided_at IS NULL` and the claim id is still present".

### S5 (info): `_refresh_pack_status` flushes before the `try` around `commit`
In `attest_claim` (routes/tender.py ~803), `db.flush()` inside `_refresh_pack_status` sends the INSERT, so a unique-index
violation would surface there as a 500 rather than a 409. The pack lock makes this unreachable through the routes today. A
cheap hardening is to move the flush inside the `try`.

## Recommended board tasks (for the Studio Lead; nothing is exposed now, no urgent ping)
- T-312 follow-up: owner-only delete of a pack with attestations (S1).
- T-312 follow-up: refuse format and bidi characters in the attestation note, and count visible length (S2).
- T-312 follow-up: strict, fail-closed parsing of `ATTESTATION_ENABLED` (S3).
- Slice 2 (UI): render `note` and `span` as text only, and add the attestation disclosure to the privacy notice draft (marked DRAFT, not legal advice).
