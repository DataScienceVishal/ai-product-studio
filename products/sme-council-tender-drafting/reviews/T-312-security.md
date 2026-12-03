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

## Re-check 1 (security agent, 2026-12-03): PASS (one new low follow-up, S6)

- Scope: code `199b0905`, diffed against `bac2e5ce` (routes/tender.py, tender/export.py, tender/gate.py, tests/test_tender_t312.py). Branch head `7945418b` adds only T-312-build.md.
- Ran in a separate worktree (Postgres 16, Python 3.11, fresh venv from requirements-dev.txt): `pytest -o addopts="" tests/test_tender_t312.py tests/test_migrations.py tests/test_tender_model.py tests/test_tender_export.py`, **142 passed**, 0 failed.
- I also probed `attest_note` directly from a scratch script (not committed). No dependency files changed, so the earlier `pip-audit` result still holds. A grep of the fix diff for keys, tokens and passwords found nothing.

| Finding | Status | Evidence |
|---|---|---|
| S1 member deletes a pack with attestations | FIXED | `delete_pack` now also counts `ClaimAttestation` rows for `(tenant, pack)` in the `audited` test, and that count includes voided rows. `test_member_cannot_delete_a_pack_with_attestations_but_the_owner_can` checks three things: a member gets 403 on an active attestation, a member still gets 403 after the attestation is withdrawn, and the owner gets 204 with the rows cascaded. `test_member_can_still_delete_a_pack_without_audit_rows` covers the plain-pack case, so there is no regression. |
| S2 zero-width, bidi, U+2028 in the note | FIXED for the reported set (residual: S6) | The note now refuses Unicode categories Cf, Zl and Zp. The 12-character minimum counts visible characters only (not whitespace, not `_FILLERS`). `test_note_validation` adds ZW padding, RLO/PDF, U+2028, U+2029, BOM, WJ, ZWJ, spaced-out text and ideographic-space padding, and all of them return 422 with no row written. |
| S3 kill switch fails open | FIXED | `_env_flag` now enables only on `1/true/yes/on` (trimmed, any case). Any other set value disables, and an unrecognised one logs a single warning (the value is cut to 40 characters, and the log line holds no secrets). If the variable is unset, the flag defaults to on. There are 18 parametrised cases (`disable`, `disabled`, `n`, `y`, `enabled`, `2`, `tru` and `""` all give off). The fix does not log the effective value at startup when the variable is unset. That is a nice-to-have, not a requirement. |

Checks on what the fix round changed:
- **Authz:** attest, DELETE-withdraw and POST-withdraw still use `Depends(owner)` (tender.py:776, 842, 850). The fix did not touch them, and the member-403 test still passes.
- **Tenancy:** the new `reqs` argument to `effective_attestations` comes from `load_rows`, which is already tenant- and pack-scoped. The loader still filters `ClaimAttestation.tenant_id`, and the new `test_loader_filters_by_tenant` (random tenant id, real pack id) catches any removal of that filter.
- **Audit and gate integrity:** the loader now keeps only latest drafts of `confirmed` `question` requirements, and the digest's ATTEST lines use the same set. Before this fix, the header could quote an answer that was not in the file. Narrowing the set only fails closed: if a claim drops out, the gate blocks it. Digests of sign-offs made before T-312 have no ATTEST lines, so they are unchanged (`test_old_signoff_without_attestations_stays_valid` passes). Coverage `attestable` is `[]` when the flag is off.
- **Export header:** the note still goes through python-docx escaping and `clean()`. Since S2, it can no longer carry bidi overrides or line and paragraph separators into the header.

### S6 (low, new follow-up): C1 controls and combining-mark padding still get through `attest_note`
The new docstring says the note refuses Cc characters. But `LINE_BAD` only matches C0 and DEL (`[\x00-\x1f\x7f]`), and the category test lists only Cf, Zl and Zp. Probe results:
- `"Payroll export\u0085Nov 2026"` (NEL, a Unicode line break) and `"\u009b"` (CSI) are **accepted** and reach the docx header unchanged, because `_XML_BAD` does not strip them. NEL can get around the one-line rule in the same way U+2028 did.
- `"abc" + "́" * 9` (combining marks) and `"abc" + "️" * 9` (variation selectors) are **accepted**. They show as 3 characters but count as 12 "visible" characters.
- Private-use and unassigned code points are accepted (cosmetic only).

The impact is the same class as S2, and it is still low: the owner is the only writer, and the `Signed as true ... by {email}` line is a separate paragraph that this cannot affect. Fix: add `"Cc"` (and optionally `"Co"`, `"Cn"`) to the refused categories. Leave out `Mn`, `Me` and `Cf` from the visible count, or count grapheme clusters instead. Add the four probe strings to `test_note_validation`.

Board task: T-312 follow-up S6 (attestation note: refuse C1 controls, exclude combining marks from the visible count). Earlier follow-ups still open: S4 (void orphaned attestations on re-check), S5 (flush inside `try`), and slice 2 UI text-only rendering plus the privacy notice DRAFT line. Nothing is exposed and the branch is not deployed, so no urgent ping is needed.
