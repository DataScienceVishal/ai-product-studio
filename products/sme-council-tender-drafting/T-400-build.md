# T-400 build note: rate limit and version cap on draft saves (security M1)

Fixes T-389 M1: `PUT /api/requirements/{id}/draft` had no rate limit and no cap on stored versions.

## Test results
Full backend suite (Postgres 16, port 5433, whole-repo worktree, excluding eval-only test_tender_l3/l4): 13436 passed, 60 skipped, 31 xfailed, 0 failed. 5 new tests (rate limit, cap with referenced kept, refuse 409, default sanity, size limit 422). No frontend change, so vitest and build not run.

## Changes (all under `app/backend` unless noted)
- `app/config.py`: `tender_draft_saves_per_minute = 60` (per tenant), `tender_max_draft_versions = 50` (per question).
- `app/routes/tender.py` `edit_draft`: per-tenant limiter key `tender_draft_save:{tenant}` (same `limiter.check` as `_rate`, own setting). 429 `rate_limited` with Retry-After.
- `app/tender/draft.py` `enforce_version_cap`, called before `save_version` on user edits.
- `app/DATA.md`: drafts retention row updated.
- Tests in `tests/test_tender_caps_t253.py` (T-400 section).

## Limits
- 60 saves a minute per tenant. The frontend saves only on the Save button (no autosave), so a person never gets near it.
- The frontend already shows the server's 429 message in the answer page's alert (`errorText`), so no frontend change.
- 50 versions per question. Per-draft size limit confirmed: `DraftIn.text` max_length 30000 (422 above; tested).

## Prune vs refuse: both, by safety
When a save would exceed the cap, delete the oldest versions that nothing refers to. A version is protected if it is the latest, has any `claims` rows, or has a `claim_attestations` row (both FK to the draft id; claims would cascade-delete, attestations would be lost from the audit). Sign-offs hold a digest of latest drafts only, and exports reference the sign-off, not drafts, but the evidence purge keeps evidence cited by drafts of exported packs, so if the pack has any export record nothing is pruned. If not enough can be pruned, the save is refused with 409 `too_many_versions` and a plain message. Sign-off/export-locked packs refuse edits anyway.
Risk: a question that is checked after every edit keeps every checked version, so the cap can then refuse (409) rather than prune. That is the safe direction; bounded by the check limits.

## Review fix (T-400 review Medium)
Claim-check rows no longer protect a version (they cascade with it; the latest version's check stays). Only the latest version and versions with an attestation are kept, and nothing is pruned when the pack has an export record. The 409 now says which of those two reasons applies and suggests copying the text or asking support, instead of "reopen the pack". New tests: claim check after every edit never gets stuck, attested versions kept, exported pack never pruned.
