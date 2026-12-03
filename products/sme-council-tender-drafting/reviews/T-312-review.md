# Review: T-312 slice 1, signer attestation of `unsupported` claims

- Branch: `p/sme-council-tender-drafting/T-312`, reviewed at cbf3cb33 (bac2e5ce plus one board commit), diff `main...FETCH_HEAD`.
- Read: ADR/0002-signer-attestation.md, T-312-build.md, DESIGN.md 4.5 amendment, EVAL.md amendment, state/DECISIONS.md 2026-12-03T14:28Z.
- Reviewer: reviewer agent, 2026-12-03.

## Verdict: CHANGES

The gate is sound on the main question. I found no path where a claim that is not `unsupported`, a voided attestation, an attestation on an older draft or on changed text, a re-checked claim set, or another tenant's row makes `export_allowed` return True. The `pack_checked` relaxation is safe because the gate stays the judge. One correctness defect blocks merge: the export header discloses attestations from questions that are no longer in the export (C1). It is a small fix. Several fail-closed guards also have no test that would catch their removal (C2).

## Tests run

Venv from requirements-dev.txt plus pytest-xdist, local Postgres 16, from `app/backend`:

- `tests/test_tender_t312.py tests/test_migrations.py tests/test_tender_model.py`: **71 passed**.
- `tests/test_tender_gate.py tests/test_tender_export.py tests/test_tender_ai_gate.py tests/test_tender_claimcheck*.py tests/test_tender_review.py tests/test_tender_t254.py`: **6741 passed, 46 xfailed, 0 failed** (190 s).
- Full suite: see the end of this file.

### Mutation check: does `test_tender_t312.py` fail when a guard is removed?

I mutated a scratch copy of the code, not the branch, and ran `test_tender_t312.py` against each mutant.

| Guard removed | Result |
|---|---|
| gate `counts_as_attested` checks verdict == unsupported (pure tests) | killed |
| gate `counts_as_attested` checks ATTESTATION_ENABLED | killed |
| loader `ATTESTATION_ENABLED` early return | killed |
| loader "draft is the latest" | killed |
| `pack_checked` gate call (`return True`) | killed (3) |
| sign-off passes claims into the digest | killed (3) |
| `_refresh_pack_status` | killed (3) |
| route: verdict, latest draft, body hash, pack_locked, already_attested, pack match, flag | killed |
| **loader `c.span != a.claim_span`** | **survives** |
| **loader hash checks (`a.text_sha256 != d.text_sha256`, recomputed hash)** | **survives** |
| **loader `c.verdict != "unsupported"`** | **survives** (the gate checks it again) |
| **loader `ClaimAttestation.tenant_id == tenant_id` filter** | **survives** (pack_id still filters) |
| **`pack_checked` uses `ATTESTATION_ENABLED` to choose allowed statuses** | **survives** (the gate blocks anyway) |
| **route `req.status != "confirmed" or req.kind != "question"`** | **survives** |
| **withdraw `ClaimAttestation.pack_id == pack_id`** | **survives** (tenant scope still applies) |

Every surviving mutant is caught by a second layer today, so none of them is an open hole. They are still defence in depth with no test, and the next refactor could drop the second layer without anything going red. See C2.

## Critical issues

### C1 (High, correctness and disclosure): the export header lists attestations from removed questions, and miscounts

- `app/tender/export.py:93-121` `effective_attestations` keeps an attestation when its draft is the latest of *any* requirement in the pack. It never checks that the requirement is still `confirmed` and of kind `question`. `render` (export.py:160-167) then prints every row in `rows.attestations` in the header. The body (export.py, `render` table loop) prints only confirmed questions. `gate.drafts_digest` (gate.py:115-117) uses the same "latest of any requirement" set, so the digest also covers those rows.
- Scenario, reproduced with a scratch test against the branch code:
  1. Two confirmed questions, each with an `unsupported` claim.
  2. Attest the claim in Q1.
  3. `PATCH /api/requirements/{Q1}` `{"status": "removed"}`, which `edit_requirement` allows in drafting or ready. The pack goes to drafting.
  4. Attest the claim in Q2. The pack goes to ready.
  5. Sign off and export: 200.
  6. The header says `Signed as true without evidence by owner@acme.test: 2 sentence(s)` and prints Q1's sentence and note, although Q1 is not in the document. Changing Q1's kind from `question` to `mandatory` has the same effect.
- Why it matters: the buyer-facing file states a false count and quotes text from an answer the firm removed. That text could be wrong, confidential or about another bid section. The disclosure is the main mitigation the ADR gives for rubber-stamping, so it has to describe exactly what is in the file.
- Fix: in `effective_attestations`, pass the requirements and keep a row only when its draft is the latest draft of a requirement with `status == "confirmed" and kind == "question"`. That is the same set the gate and the body iterate. Apply the same filter to the ATTEST lines in `drafts_digest`, for example by building `live_drafts` from confirmed questions only, so the digest and the header cannot drift apart. The coverage read's `attestations` list then follows automatically. Add a route test for this scenario (remove, and also change kind).

### C2 (Medium, test quality): fail-closed guards with no test

The bar for this task is "fail closed". The loader checks of span, hash, verdict and tenant, the route's requirement-status check, and the `pack_checked` flag branch can each be deleted with `test_tender_t312.py` still green (table above). Add targeted tests:

- **Loader, pure-ish DB test:** create an attestation row, then:
  - mutate `claim.span`: expect not effective;
  - mutate `claim.verdict` to `contradicted`: expect not effective;
  - set `a.text_sha256` to another hash: expect not effective;
  - set `draft.text` without updating `text_sha256`: expect not effective;
  - insert a row with a different `tenant_id` but the same `pack_id`, through raw SQL that bypasses the FK or via a second tenant: expect not effective.
- **Route:** attest on a question whose requirement was set to `removed` (or changed to `mandatory`): expect 409 `claim_not_attestable`.
- **Withdraw:** `DELETE /api/packs/{other_pack_of_same_tenant}/attestations/{aid}`: expect 404.
- **Flag off:** with `ATTESTATION_ENABLED=False`, a `blocked` draft whose only bad claim is attested: `pack_checked` must be False, and the reopen or finish_check status must be `drafting`.
- **Re-check (same text):** run `check_now` again after attesting. The new claim rows must not be attested, the pack must go to `drafting`, and a sign-off from before must give `digest_mismatch`. The ADR names this risk and no test covers it end to end.

## What I checked and found correct

- **Gate** (`gate.py:counts_as_attested`, `export_allowed`): only an exact `unsupported` verdict with `attested` and the flag on stops counting. `contradicted`, `unchecked`, unknown verdicts, `Unsupported` (case) and model-decided `opinion` still block. `bad_citation`, `evidence_removed`, `over_limit`, `not_checked` and `missing_draft` are untouched.
- **`pack_checked`** (claimcheck.py:3300): accepting `blocked` is safe. `claims_blocked` is in `BLOCKING_CODES`, `blocking()` and the gate use the same verdict test, and the gate is run in the same transaction after the flush. With the flag off, only `checked_ok` is accepted.
- **Attestation binding:**
  - `attested` is set only in `export.gate_inputs` from `effective_attestations`. Nothing else constructs a GateClaim with `attested=True`.
  - The row must be non-voided, on the latest draft, for the same claim id and span, and on a hash equal to the stored hash and the recomputed one.
  - A re-check deletes and re-creates claim rows (`store_check`), so old rows match nothing.
  - An edit makes a new draft version, so old rows are on a non-latest draft.
- **Digest:** with no attestations the digest string is byte-identical to the old one, and `test_old_signoff_without_attestations_stays_valid` covers it. A withdraw after sign-off gives `digest_mismatch` and `claims_blocked`. Attest after sign-off gives 409 `pack_locked`. Reopen sends the pack to `drafting` while the claim blocks.
- **Authorisation and tenancy:**
  - All three routes use `Depends(owner)`.
  - The pack is fetched with `get_scoped` before `_rate`, so another tenant gets a 404 and spends nothing.
  - The claim and draft are tenant-scoped, and the requirement's pack must equal the path pack.
  - Withdraw is scoped by tenant and pack, with `FOR UPDATE` on the row.
  - The pack row is locked (`_lock_pack`), so attest, sign-off, reopen and a claim check's `FOR SHARE` are serialised.
  - A concurrent double attest hits the partial unique index and gets 409.
- **Rate limit and audit:** per-tenant `tender_attest` bucket, shared by attest and withdraw. A log line carries the pack, claim, attestation and user ids. The row itself is the audit record: soft void with `voided_by`, kept through re-checks, included in the account export.
- **Migration 0020:**
  - Composite tenant FKs to `tender_packs` and `drafts`, with CASCADE only from the pack and draft.
  - `SET NULL` for users.
  - Partial unique index `(tenant_id, claim_id) WHERE voided_at IS NULL`, and `uq (tenant_id, id)`.
  - Downgrade drops the table and is marked destructive.
  - It matches the model, and the migration tests pass.
- **Docx injection:**
  - The note is trimmed and must be 12 to 500 characters with at least 3 letters.
  - `LINE_BAD` rejects control characters and newlines.
  - `clean()` strips characters that are not valid in XML, and python-docx escapes the text.
  - No field codes or hyperlinks are built from user text.
- **Kill switch:**
  - The routes return 409 `attestation_disabled`.
  - The loader returns `[]`, and the gate and digest ignore `attested`.
  - Withdraw stays allowed, which is correct because it only blocks more.
  - A pack signed with attestations becomes non-exportable (`digest_mismatch` and `claims_blocked`): fail closed.

## Suggestions (not blocking)

1. **S1, header size** (export.py:160-167). The Word header repeats on every page. Ten attestations with 500-character notes can push most of each page's area into the header. Keep one summary line in the header, for example `Signed as true without evidence by X: N sentence(s), listed in the disclosure section`. Put the sentences and notes in a disclosure section or table at the start or end of the body.
2. **S2, bidi and format characters in the note.** `LINE_BAD` covers ASCII control characters only. U+202E and other Cf characters pass, so a note could make the disclosure line display in a misleading order. Reject category Cf characters other than ZWJ/ZWNJ, or at least the bidi overrides, in `attest_note`.
3. **S3, orphaned active rows.** After a re-check or an edit, the old row stays `voided_at IS NULL` but counts for nothing, and the coverage read does not list it. That is fine for gating, but the audit trail cannot tell "withdrawn" from "superseded". Consider voiding superseded rows in `store_check` and on a new draft version, with a `void_reason`. Alternatively, list them as `stale` in the coverage read so slice 2's UI can show "needs attesting again".
4. **S4, coverage `attestable`** (routes/tender.py:706). When `ATTESTATION_ENABLED` is off, the list is still filled. Return `[]` so a UI cannot offer a button the route will refuse.
5. **S5, status after the flag is turned off.** A pack that was `ready` because of attestations stays `ready` after a restart with the flag off, while sign-off returns `export_blocked`. Fail closed, but the screen is misleading. Document it in the ADR revert steps, or re-judge `ready` packs lazily on the coverage read.
6. **S6, removed signer.** An attestation whose signer account was deleted still counts, and the header says "an account since removed". This matches the sign-off precedent. Record in the ADR that it is intended.
7. **S7, re-check rework.** A re-check on unchanged text invalidates every attestation, which is fail closed. Slice 2's UI should warn before a re-check that N attestations will need redoing.
8. **S8, branch hygiene.** The head commit cbf3cb33 is a `state/BOARD.md` change on the product branch. State files go to `main` (CLAUDE.md section 9). Make sure the merge does not carry a stale board over main's.

## Full suite
`python -m pytest -q -n 6 -o addopts=""` on the branch tree (cbf3cb33): **8723 passed, 1 skipped, 46 xfailed, 0 failed** (342 s). This matches the build note.

The C1 reproduction is a scratch test outside the repo: two questions, attest Q1, remove Q1, attest Q2, sign off, export. The header showed `Signed as true without evidence by owner@acme.test: 2 sentence(s)` and listed Q1's sentence.

## Re-check 1

- Reviewed at code commit 199b0905, branch head 7945418b, diff `bac2e5ce..199b0905`. Read T-312-build.md "Fix round 1" and reviews/T-312-security.md.
- Reviewer agent, 2026-12-03, in a separate worktree from `git fetch origin p/sme-council-tender-drafting/T-312`.

### Verdict: PASS

Every blocking finding is fixed, and each fix has a test that fails when the fix is removed. I tried to break the fixes and found no way to export or count an invented claim. I also found no auth regression. The two new nits below are low and UI-only.

### Findings, one by one

| Finding | Status | Evidence |
|---|---|---|
| C1 header and digest count attestations from removed or re-kinded questions | **Fixed** | `export.effective_attestations` now takes `reqs` and keeps only drafts of `confirmed` + `question` requirements (export.py:104-109). `gate.drafts_digest` builds `live_drafts` from the same set (gate.py:129-130). There is one loader: `claimcheck.load_gate_inputs` goes through `export.load_rows`, so sign-off, `pack_checked`, coverage and export cannot drift apart. Tests: `test_header_and_digest_ignore_attestations_of_a_question_that_left_the_export[removed,mandatory]` and `test_digest_attest_lines_cover_confirmed_questions_only`. |
| C2 fail-closed guards untested | **Fixed** | New loader tests for span, verdict, both hash checks and tenant filter. New tests for route status/kind, withdraw pack filter, the `pack_checked` flag branch, and a re-check of the same text. The build note's mutation table says all are killed. I re-ran three mutants myself (below). |
| S2 bidi/format characters in note (also security S2) | Fixed | Cf/Zl/Zp are refused, and the minimum counts visible characters. |
| S4 `attestable` filled with the flag off | Fixed | routes/tender.py:715 `if draft_ids and gate.ATTESTATION_ENABLED`. |
| Security S1 member deletes a pack with attestation audit rows | Fixed | `delete_pack` counts any `claim_attestations` row, withdrawn ones included. |
| Security S3 flag fails open on typos | Fixed | `_env_flag` accepts only `1/true/yes/on`. Any other set value disables the flag and logs one warning. |
| S1, S3, S5, S6, S7, security S4/S5 | Deferred | Listed as follow-ups in the build note. None of them is blocking. |

### My own mutation spot-checks (`tests/test_tender_t312.py`, `-n 4`; files restored with `git checkout` afterwards, tree clean)

| Mutant | Result |
|---|---|
| export loader confirmed-question filter disabled (`if False and ...`) | killed: 2 failed, 93 passed |
| digest `live_drafts` built from all latest drafts | killed: 1 failed, 94 passed |
| coverage `attestable` ignores the flag | killed: 1 failed, 94 passed |

### Break attempts (scratch test file `tests/test_zz_rev312_scratch.py`, run then deleted, never committed): 10 passed

1. Remove Q1 or re-kind it to `mandatory` after attesting it, attest Q2, then sign off. The requirement PATCH while signed gives 409. Reopen, restore Q1, and export is 409 (`digest_mismatch`/`no_signoff`): bringing an attested question back needs a new sign-off. (2 cases.)
2. Withdraw the only attestation, then a member tries `DELETE /api/packs/{id}`: 403. The pack is still there.
3. Attest, edit the draft, edit it back to byte-identical text. The attestation is not revived (it belongs to the old draft id), export is blocked, and sign-off gives 409.
4. After sign-off, insert a newer draft row with identical text and check hashes behind the API. Export gives 409, because the attestation is on a superseded draft.
5. Flag set to `""`, `disable`, `nope`, `0` on a signed, attested pack: `_env_flag` gives False, export gives 409, and `attestable` and `attestations` are both `[]`. (4 cases.)
6. Notes with RLO (U+202E), LRI (U+2066), zero-width padding, single-letter spacing, and ideographic-space padding under 12 visible characters: all 422.

Non-owner and cross-tenant routes were already covered by existing tests, which I re-read: a member gets 403 on attest, DELETE withdraw and POST withdraw; another tenant gets 404 on attest via either pack, and 404 on withdraw. A same-tenant withdraw through the wrong pack gives 404 (new test).

### Full suite on the exact tree (199b0905 code; 7945418b adds only the note)

`cd app/backend && python -m pytest -q -n 6 -o addopts="" -p no:cacheprovider`, Postgres 16, fresh venv from requirements-dev.txt plus pytest-xdist (Python 3.11):
**8772 passed, 1 skipped, 46 xfailed, 0 failed** (395 s). This matches the build note's 8772 (8723 before the round, plus 49 new).

### New follow-ups (low, non-blocking)

- **N1 (low, UI):** coverage `attestable` iterates confirmed requirements of any kind (routes/tender.py:672 and 715). A question re-kinded to `mandatory` keeps its draft and claims, so its unsupported claims are still offered as attestable, and the route then refuses them with 409 `claim_not_attestable`. Filter `req_of` to `kind == "question"`. This does not affect gating or export.
- **N2 (info):** if an attested question is removed and later restored with unchanged text, its old attestation counts again. A fresh sign-off is still required, and the signer sees it in the coverage read. This is acceptable, but slice 2's UI should show it as "previously attested" rather than silently carrying it.
- The earlier follow-ups stay open: S1 (header size), S3/security S4 (void or mark superseded rows), S5, S6, S7, security S5. S8: the branch still carries a `state/BOARD.md` change, so merge with care so main's board is not overwritten.
