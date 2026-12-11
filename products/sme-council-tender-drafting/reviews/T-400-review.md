# T-400 review: draft-save rate limit and version cap (security M1 from T-389)

Branch `p/sme-council-tender-drafting/T-400` at d187ae74, diff vs `main` (6 files, +118/-5). Reviewer: reviewer agent, 2026-12-11.

**Verdict: PASS** (no Critical or High findings; 1 Medium and 4 Low for a follow-up task)

## Summary

`PUT /api/requirements/{id}/draft` is now rate limited (60/min per tenant, key `tender_draft_save:{tenant}`, the same
`app.state.limiter.check` that `_rate` uses for the other heavy routes, with its own setting) and capped at 50 stored versions per
question. Before saving, `enforce_version_cap` prunes the oldest versions that are not the latest, have no `claims` rows and no
`claim_attestations` row, and prunes nothing if the pack has any `exports` row. If it cannot free enough, it returns 409
`too_many_versions`. M1 is closed: both the request rate and the storage per question are now bounded on the user-edit path.

## Tests

- Run by the reviewer on a throwaway Postgres 16 on port 5437 (torn down afterwards):
  `test_tender_caps_t253.py`, `test_tender_draft*.py` (7 files), `test_tender_export.py`, `test_tender_t312.py` (attestations):
  **490 passed, 0 failed** in 102 s. The `-k draft` subset of the caps file: 6 passed.
- Three probe tests the reviewer wrote outside the repo (deleted afterwards), all passed:
  1. A pack with an `exports` row: the save at the cap returns 409 and nothing is deleted.
  2. A version with only an attestation (no claims) is kept while the versions around it are pruned, and the count stays at or under the cap.
  3. A claim check after every edit (claim row on each new latest version), cap 4: the codes were `[201, 201, 201, 201, 409, 409]`, so the 409 dead end can be reached (finding 1).
- Builder's full suite: 13,436 passed, 60 skipped, 31 xfailed (not re-run here; the count gap is being looked at separately).

## FK and relation audit (can pruning delete something still referenced?)

Every relation to `drafts.id` (models, migrations and code that reads it):

| Referrer | Constraint | Handling in prune |
|---|---|---|
| `claims.draft_id` | `fk_claims_draft` (tenant_id, draft_id), ON DELETE CASCADE | protected: any version with claim rows is kept |
| `claim_attestations.draft_id` | `fk_claim_attestations_draft`, ON DELETE CASCADE | protected, voided or not |
| `signoffs` | no FK; `drafts_digest` of the latest drafts only | latest is never pruned; editing is refused while signed |
| `exports` | FK to signoff and pack, not to drafts | whole pack excluded if any export row exists; this also keeps the evidence-purge rule in `maintenance._purgeable_evidence` (old drafts of exported packs) intact |
| `ai_tasks`, `ai_cache` | keyed by pack/requirement and hash, no draft id | not affected; the claim-check worker re-reads the draft by id and skips it if it is gone (`claimcheck.py:5309`) |
| coverage, export, gate, `/claims` route | read the **latest** draft per question only | not affected |

Every query in `enforce_version_cap` filters on `tenant_id`, and the DELETE has `tenant_id` and the victim ids. Tenant scoping is correct.

## Race safety

`edit_draft` takes the pack row `FOR UPDATE` (`_lock_pack`) and then the per-question advisory lock `draft:{req_id}` before it
counts and prunes. Every other writer is serialised against that:
- The AI draft worker takes the pack `FOR SHARE` and then the same advisory lock in `save_version`.
- The claim-check `store_check` takes the pack `FOR SHARE` before it writes claim rows.
- `attest_claim` uses `_lock_pack`.

So no claim or attestation can land on a version between the protection query and the DELETE, and two overlapping saves of
the same question run one after the other. Count, prune and insert happen in one transaction. No race found.

## Findings

1. **Medium: the 409 is a permanent dead end that the user cannot clear, and the message gives wrong advice.**
   `app/tender/draft.py:491-499`. Claim rows on a superseded version protect it forever. A question that is claim-checked after
   most edits (the normal fix-and-recheck loop) therefore piles up protected versions. Probe 3 reached 409 at cap 4. At cap 50
   that takes about 49 check cycles on one question, so it will be rare but possible on a long-lived bid. Once a question hits
   it, there is nothing the user can do: "reopen the pack" does nothing (the pack is not locked, since locked packs get
   `pack_locked` first), and there is no support tool to prune. The question is stuck until the pack is deleted.
   Judgement: this is acceptable to ship because it fails safe, but it needs a follow-up. Superseded claim rows are never read:
   export, the gate, coverage, `/claims` and the attestation offer all use the latest draft only, and the one place that reads
   old drafts' claims (`_purgeable_evidence`) only covers exported packs, which are already excluded. So the safe change is to
   protect a non-latest version only if it has an attestation (or the pack has an export), and let its claim rows cascade.
   Fix the message as well: drop "reopen the pack" and say what is actually true.
2. **Low: AI drafts bypass the cap, so it is soft.** `draft.py:559` (`author="ai"`) calls `save_version` without
   `enforce_version_cap`, so redrafts can push a question above 50, and the next user edit then prunes several at once (or gets
   409). This is bounded by the AI budget and the live-task cap, so it is not an abuse path. Either call the cap there too or
   note in DATA.md that the cap is enforced on user saves.
3. **Low: a pack that was exported and then reopened never prunes again.** After 50 versions on any question it is a permanent
   409 (same dead end as finding 1, on a smaller population). This follows from the stated design; record it in the follow-up.
4. **Low: tests do not cover two of the protection branches.** The export-record branch and the attestation-only branch are
   untested in the branch (the reviewer's probes 1 and 2 show they work). Add both to `test_tender_caps_t253.py`, plus one test
   that the other tenant's versions are untouched. `test_draft_default_limits_allow_normal_editing` only checks config values;
   it is fine as a guard but does not test behaviour.
5. **Low: a voided sign-off's `drafts_digest` can no longer be recomputed after pruning.** A pack that was signed, reopened (the
   sign-off is voided and kept for audit) and then edited past the cap loses the old latest versions the digest covered. There is
   no FK, and nothing re-verifies a voided digest today, so there is no break. If audit fidelity for voided sign-offs matters,
   also protect packs with any sign-off row. Otherwise, mention it in DATA.md.

## Checked and fine

- Rate limit: uses the shared limiter, and the key is per tenant and per route. It runs after auth (`me` is resolved first),
  returns 429 `rate_limited` with Retry-After, and the test shows another tenant is unaffected. 60/min is well above
  Save-button use (there is no autosave).
- `DATA.md` drafts row matches the code: 50, never the latest, claim or attestation rows protect, no pruning with an export
  record, otherwise 409.
- Config: `tender_max_draft_versions` has `ge=2`, so `rows[-1]` can never index an empty list. The 30,000-character
  `DraftIn.text` limit is still enforced (422 test).
- Version numbering stays monotonic because the latest version is never pruned, so `max+1` is unchanged and the
  `(requirement_id, version)` unique constraint holds.
- Performance: one COUNT on the indexed `requirement_id` per save. The prune path runs only at the cap, and its queries are
  bounded at about 50 rows.

---

## Re-check 1 (28ed2ebf, 2026-12-11)

**Verdict: CHANGES.** The Medium is closed, but two small edits are needed before merge. They are documentation and an unused import, with no logic involved; a re-check by diff is enough.

The re-check covered the diff since d187ae74. The merge of origin/main (f2d695ff) brings in only the welcome page (`spa.py`, `test_spa.py`, frontend, PNGs), with no overlap with this change. The review fix itself is 28ed2ebf.

### Finding 1 (Medium): CLOSED
- `enforce_version_cap` now protects only the latest version and versions with a `claim_attestations` row. Nothing is pruned when the pack has an `exports` row.
- Claim rows on old versions now cascade away with their version. This is safe because:
  - Export, the gate, coverage, `/claims` and the attestation offer all read the latest draft only.
  - The evidence-purge rule that reads old drafts' claims applies only to exported packs, and those are excluded.
- The pack `FOR UPDATE` lock plus the advisory lock still serialise the prune against `store_check`. If a check task's draft was pruned mid-flight, the task finds the row is None and skips it.
- The 409 message names the actual reason (exported pack, or attestations) and no longer says "reopen the pack".
- New tests cover these cases:
  - A claim check after every edit, with cap 4 and 12 edits: every save is 201 and the question never gets stuck.
  - Attested versions are kept, and the next save is a 409 that mentions attestations.
  - An exported pack is never pruned.
- Behaviour checks, in place of the probes from the first review.

### New findings
6. **Low, must fix before merge: `app/DATA.md:25` is now wrong.** It still says the pruned versions are those "with no claim-check rows or attestation". Since 28ed2ebf, claim-check rows no longer protect a version, and their claim rows are deleted with it. The retention register therefore says more is kept than really is. Change it to: oldest versions without an attestation are deleted, together with their claim-check rows (never the latest, none when the pack has an export record). The `claims` row's "Deleted" column should also add "or when the cap prunes its draft". The T-400-build.md "Prune vs refuse" paragraph is also stale, but the "Review fix" section below it corrects it. That is acceptable.
7. **Low, must fix before merge: unused import.** `Claim` in `app/tender/draft.py:24` is now unused (ruff F401, new in this commit). The other 5 ruff findings in the file were there before.
8. **Nit: the wording of the 409 advice.** "Copy your text into another question or ask support to archive old versions" names a support action that has no tooling yet. It is acceptable for now. Add it to the follow-up list, along with Lows 2, 3 and 5 from the first review, which are unchanged. The comment on the PUT line in `test_attested_versions_are_kept_and_cap_then_refuses` reads like a note to self; tidy it.

### Tests
Run on a throwaway Postgres 16 on port 5437, torn down afterwards: `test_tender_caps_t253.py`, `test_tender_draft*.py` (7 files), `test_tender_export.py`, `test_tender_t312.py`. Result: **491 passed, 0 failed** in 80 s. The builder reported the full suite as 13,484 passed, 61 skipped, 31 xfailed, 0 failed; that was not re-run here.

---

## Re-check 2 (bcf6db5d, 2026-12-11, by diff)

**Verdict: PASS.** T-400 can merge.

- **Diff checked.** origin/main is an ancestor of bcf6db5d, and `git diff origin/main bcf6db5d` touches only the 6 T-400 files (build note, DATA.md, config.py, routes/tender.py, draft.py, test_tender_caps_t253.py). Everything else in `28ed2ebf..bcf6db5d` came in with the origin/main merge beffdd23 (T-388, T-399 and state files). The fix commit itself changes only two things:
  - **Finding 6 closed.** `app/DATA.md:25` now says the oldest versions are deleted together with their claim-check rows, except the latest and any with an attestation, none when the pack has an export record, and otherwise 409. This matches the code. The `claims` row's "cascade" covers the cap prune.
  - **Finding 7 closed.** The unused `Claim` import is removed from `app/tender/draft.py:24`.
- **Full suite.** I spot-checked the builder's logs `/tmp/run400_{0..3}.log`: 3045 + 3550 + 4920 + 1977 = 13,492 passed, 11 + 37 + 10 + 3 = 61 skipped, 6 + 11 + 14 = 31 xfailed, and no failures or errors in any shard. This matches the claimed 13,584. The logs finished at 17:31-17:33, a few minutes before the 17:36 commit. The only change in the commit after them is a doc line and an import removal, so this is acceptable. I did not re-run the suite for this re-check; in re-check 1, my targeted run of the caps, draft, export and t312 files was 491 passed.
- **Follow-up, not blocking.** Lows 2, 3 and 5 from the first review and nit 8 from re-check 1 should go into a follow-up task.
