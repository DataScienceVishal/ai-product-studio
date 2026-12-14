Verdict: PASS

# Review: p/sme-council-tender-drafting/T-313b (T-313 slice 2, signer attestation follow-ups)

Reviewed head f258969a against origin/main (merge base from build note: 32de4004). Reviewer: `reviewer` agent, 2026-12-14.

## Summary
The branch closes T-312 review items S1, S3 (security S4), S5 and S6 (both as ADR text), plus the T-313 review lows (note counting for Indic/Thai, a narrower `IntegrityError` catch, and a fixed test case). Gating does not change. `supersede_attestations` only voids rows that `effective_attestations` already ignored. The export still discloses every attestation that counts. The new tests cover each change. I found no blocking issue.

## Evidence
- Targeted tests, exact branch tree, Python 3.12, local Postgres:
  `TEST_DATABASE_URL=... python -m pytest -q -o addopts="" -p no:cacheprovider tests/test_tender_t313b.py tests/test_tender_t313.py tests/test_tender_t312.py tests/test_migrations.py tests/test_tender_export.py`
  gave **162 passed, 0 failed** (69 s). I did not rerun the full suite. The build note reports 13976 passed and 0 failed.
- Probe tests (scratch file, deleted afterwards, not committed):
  - A real duplicate active row flushed against Postgres raises `IntegrityError` with `e.orig.diag.constraint_name == "uq_claim_attestations_active"`. So the narrowed catch at `routes/tender.py:892-899` matches the real index name. The fake used in the old test (`uq_claim_attestation_live`) never did.
  - A note containing `<w:t>&amp; "x" </w:p>` attests, signs off and exports (200). The text appears verbatim in the disclosure table: python-docx escapes cell text, and `clean()` strips XML-invalid code points. Signer emails take the same path.
  - Note gaming: `"abc" + ".́"*5` is accepted. So is `"abc........."` on main, so the one-mark-per-base rule opens nothing new. The 12-character and 3-letter floor stays a speed bump, as ADR 0002 already says.

## Checks requested
- **A superseded attestation never counts.** `effective_attestations` (`export.py:93-125`) still filters on `voided_at IS NULL`, the latest draft, the claim row existing with the same span, and the hash. `store_check` (`claimcheck.py:5411`) supersedes only the rows of the draft whose claim rows it deletes next. Claim ids are new uuids, so those rows matched nothing before this change either. `save_version` (`draft.py:488-489`) supersedes the rows of every non-new version. Only the max version can count, so this voids nothing that counted. Tests: `test_recheck_marks_the_active_attestation_superseded` and `test_a_new_draft_version_marks_the_attestation_superseded` (status `drafting`, sign-off 409).
- **Withdrawn and superseded are told apart correctly.** `_withdraw` sets `void_reason='withdrawn'` and `voided_by` (`routes/tender.py:916`). Supersede sets `'superseded'` with `voided_by` NULL. It filters on `voided_at IS NULL`, so it never rewrites a withdrawal. The test `test_withdrawal_is_recorded_as_withdrawn_by_the_signer` re-checks after a withdrawal. `supersede_attestations` is tenant-scoped (tested with a foreign tenant id).
- **Migration 0023.** On main the only writer of `claim_attestations.voided_at` is `_withdraw`, so backfilling `'withdrawn'` is correct. Downgrade drops a nullable column only. Old code does not read it. Tested in `test_migrations.py:171-195`: backfill, nullability and downgrade.
- **Concurrent races.** Attest takes the pack row `FOR UPDATE` (`_lock_pack`, `routes/tender.py:864`). The claim-check store and the AI draft save take it `FOR SHARE`. The user edit takes it `FOR UPDATE`. So an attest cannot interleave with a supersede plus claim delete. Even if one did, the leftover active row would point at a deleted claim or a non-latest draft and count for nothing (fail closed). The next re-check of that draft would supersede it.
- **Export discloses everything.** `_disclosure` (`export.py:152-168`) writes one table row per entry of `rows.attestations`, the same list the header counts and the digest covers, with no filtering. The header line per signer keeps its count (`export.py:186-191`). `test_unsupported_claim_blocks_until_attested_then_signs_and_exports` asserts the exact row (span, signer, note). The T-312 C1 test asserts that a question dropped from the export is not quoted in the body.
- **Note rule.** `routes/tender.py:686-706`. Thai, Devanagari and Tamil notes pass. Stacked marks count once. Co, Cn and Cs are refused, and Cs also turns what used to be a DB encode 500 into a 422. Tests cover all three.

## Critical issues
None.

## Suggestions (non-blocking; for a later slice)
1. **Disclosure "Question" column can be blank** (`export.py:167`). It shows only `r.ref`. When a question has no ref, the cell is empty, while the body heading falls back to the question text (`export.py:204-205`). Use the same fallback, for example `clean(r.ref or r.text[:80])`, so a buyer can map each sentence to its answer.
2. **Unexpected `IntegrityError` log has no constraint name** (`routes/tender.py:897`). The comment and the ADR say "logged by name", but `extra` carries only the pack and claim ids. Add `"constraint": constraint_name`.
3. **`test_other_integrity_errors_are_not_reported_as_already_attested`** (`test_tender_t313.py:393-408`). The `with pytest.raises(...)` block raises its own `IntegrityError`, so it passes whether the app raises or returns any non-409. It still catches the regression that matters (a 409). Simpler: `with pytest.raises(IntegrityError): attest(client, pid, t)`, since TestClient re-raises server exceptions. Better still, add a real-index test like my probe: insert a duplicate active row and assert the constraint name.
4. **Migration re-run mislabels history.** After downgrade and then upgrade, rows that were superseded are backfilled as `'withdrawn'`. Rows with `voided_by IS NULL` cannot be told apart from withdrawals whose user was later removed, so this cannot be fixed in SQL. Add one line to the migration docstring.
5. **No CHECK constraint** on `void_reason IN ('withdrawn','superseded')`, or on `voided_at IS NULL` matching `void_reason IS NULL`. It is cheap data-integrity insurance for the audit trail.
6. **ADR wording.** "It also frees the active unique index, so the claim can be attested again" overstates this. The re-check gives the claims new ids, so the index never blocked re-attesting. Supersede is about the audit trail only.
7. **Pre-existing, not introduced here.** `Mc` spacing marks (for example Devanagari `ा`) still count as bases, so `"abc" + "ा"*9` passes. These marks are visible and the floor is a speed bump, so low priority.
8. **Cn is tied to Python's Unicode version** (15.0 in Python 3.12). Characters from Unicode 15.1 and later (new emoji, CJK Ext I) get a generic 422. This is acceptable, but worth a comment.

## Maintainability
Naming and comments are clear. `supersede_attestations` is small and tested on its own. In `_disclosure`, `req_of` uses a linear `next()` per draft (O(drafts x requirements)). That is fine at pack scale.
