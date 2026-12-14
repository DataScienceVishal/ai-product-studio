# T-313b build note (T-313 slice 2, signer attestation follow-ups)

Branch `p/sme-council-tender-drafting/T-313b`, from main 32de4004.

## What changed
1. **S1 header size.** `app/backend/app/tender/export.py`: the Word header keeps one line per signer ("Signed as true without evidence by X: N sentence(s), listed in the disclosure section"). New `_disclosure()` adds a body section "Disclosure: sentences signed as true without evidence" (table: Question, Sentence, Signed as true by, Source given) before the claims appendix; absent when nothing is attested. Word is the only export format.
2. **S3 / security S4 superseded.** Migration `20261214_0023_attestation_void_reason.py` adds `claim_attestations.void_reason` (backfills 'withdrawn'). `draft.supersede_attestations()` is called by `claimcheck.store_check` and `draft.save_version`: active rows of the replaced drafts get `voided_at`, `void_reason='superseded'`, `voided_by` NULL. Withdraw sets 'withdrawn'. Gating unchanged (those rows already counted for nothing).
3. **Slice-1 lows.** `attest_note` (`routes/tender.py`): each base counts one plus at most one following Mn/Me mark; Co/Cn/Cs refused; `except IntegrityError` only maps `uq_claim_attestations_active` to 409, anything else is logged and re-raised. Test case fixed to 'abcd'+marks.
4. **ADR.** `ADR/0002-signer-attestation.md` amendment: removed-signer attestation counts (intended), revert steps for packs left `ready` (fail closed). Lazy re-judge NOT built (GET with side effect; documented instead). DESIGN.md line updated.

## Tests
New: `tests/test_tender_t313b.py` (20 cases), migration test in `tests/test_migrations.py`, changes in `test_tender_t312.py` and `test_tender_t313.py`.
Full suite, exact branch tree: `cd app/backend && TEST_DATABASE_URL=postgresql+psycopg://studio:studio@localhost:5432/tender_test python -m pytest -q -n 3 -o addopts="" -p no:cacheprovider` -> **13976 passed, 73 skipped, 37 xfailed, 0 failed** (526 s), Python 3.12, Postgres 16.
Frontend untouched (the coverage API shape is unchanged), vitest not run.

## Risky / review
- One-mark-per-base lets 6 accented letters (each with a mark) count as 12; the 3-letter rule still applies. Accepted trade-off for Thai/Indic.
- `save_version` now runs an UPDATE on every new draft version.
- Not dropped: all four items done except the optional lazy re-judge.
