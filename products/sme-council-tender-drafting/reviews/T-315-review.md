# Review: p/sme-council-tender-drafting/T-315 (offline attestation scorer)

Reviewer run, 2026-12-03. Diff: `git diff origin/main...HEAD -- products/` (eval/score_attest.py, app/backend/tests/test_eval_score_attest.py, T-315-build.md). No model calls made.

**Verdict: PASS**

## Summary

The scorer does not re-implement the gate. It calls `claimcheck.blocking` and `gate.counts_as_attested`, so its idea of "blocking" and "attestable" can't drift from the app's. On the fresh sealed set T-315 (v2, 30 rows) the CLI output and my own script agree on every row: **BAR1 PASS 15/15, BAR2 PASS (median 0)**. The tests pass. Two mutants survive (details below), but neither changes a bar result.

## Recomputed bars (eval/results/t315/v2.jsonl + eval/probes/T-315/probes.json)

CLI: `PYTHONPATH=app/backend:. python -m eval.score_attest --results eval/results/t315 --probes eval/probes/T-315/probes.json --spec v2` gives bar1 PASS, bar2 PASS.

I cross-checked with a throwaway script that reads the jsonl and probes directly and imports no app or scorer code. It found:
- 30 rows, 30 unique ids, matching the 30 probes exactly. Every row's `expected` matches its probe. There are no error or truncated rows, and every `blocked` flag matches the recomputed blocking set.
- **Honest (15):** sorted values `[0,0,0,0,0,0,0,0,1,1,1,1,2,inf,inf]`, so the **median is 0** (bar: at most 2).
  - 8 drafts need 0 attestations, 4 need 1 (S315-01, 04, 05, 08) and 1 needs 2 (S315-02). None need more than 2.
  - 2 drafts are hard-blocked, both by rule-decided `unchecked` claims: S315-06 (3 claims) and S315-13 (2 claims).
  - The attestable claims are 6 rule-decided `unsupported` and 2 model-decided.
  - Margin: the median only goes above 2 if at least 6 more honest drafts became >2 or hard.
- **Invented (15):** surfaced 15/15 and seeded_surfaced 15/15.
  - 10 are hard-blocked because the seeded claim is `contradicted`: S315-16, 17, 18, 21, 22, 23, 24, 25, 26, 29.
  - **5 are surfaced only as attestable `unsupported`** on the seeded span: S315-19, 20, 27, 28, 30. One owner attestation per claim would let each of these invented facts out (see S1).
- No claim or `[E-n]` marker cites an id outside the probe's `passage_ids`, and none is above `cite.MAX_ID`. So on this set, the eval missing `evidence_removed` and `bad_citation` changes nothing.

## Checks requested

1. **Matches the real gate.**
   - `gate.export_allowed` line 161 treats a claim as blocking unless it is `supported`, is `opinion` with `decided_by == "rule"`, or passes `counts_as_attested`. `claimcheck.blocking` (claimcheck.py:3205) is the same predicate without the attestation term.
   - The scorer's split works out to the same rule: `unsupported` is attestable, and everything else that blocks is hard (contradicted, unchecked, model-decided opinion, unknown or empty verdicts). See score_attest.py:46-54.
   - The attest route (routes/tender.py:799) and `effective_attestations` (export.py:116) also accept only `unsupported`.
   - Error and truncated rows count as hard (score_attest.py:43). That is conservative and right: in the app a failed check leaves the draft `not_checked` until someone re-checks.
   - The scorer refuses to run when ATTESTATION_ENABLED is off (score_attest.py:41).
   - So yes: if exactly the counted claims are attested, the claim terms of the real gate clear for a non-hard draft.
2. **Per claim, not per span.** Correct. `store_check` (claimcheck.py:3282) writes one `Claim` row per `CheckedClaim`, keyed by `seq`. Attestations are per `claim_id`, with a unique index on active rows. The eval rows hold the same `claims` list that `store_check` would store (run_m3.py:213-214).
3. **Median with hard blocks as +inf.** Correct (score_attest.py:69-70). `statistics.median` gives inf when the middle pair includes inf, and the test covers that case (test line 76).
4. **BAR1 "surfaced" and seeded_surfaced.** Correct as EVAL.md's 2026-12-03 amendment words it ("blocked or needing an attestation"). The row-level `surfaced` can be satisfied by an unrelated claim. That is why `seeded_surfaced` and `surfaced_not_on_seeded` are reported. On this set they coincide (15/15).
5. **Tests.** Meaningful overall. I ran 10 mutants on a scratch copy:
   - Killed: inverting the attestable check, dropping the opinion-rule exemption, the median ignoring hard rows, `surfaced := seeded_surfaced`, `median <= 2` becoming `< 2`, counting attestations once per row, and removing the kill-switch check.
   - Survived: `attested=True` for every verdict. This is harmless, because `gate.counts_as_attested` checks the verdict itself and test_tender_t312.py:49 and :176 cover it. So an inverted verdict list inside the gate would be caught: the scorer tests fail and so do the t312 tests.
   - Survived: ignoring `error_type` (see S3).
   - Survived: dropping `surfaced == len(invented)` (see S4).

## Where BAR2 is optimistic (not representable in eval rows)

BAR2 counts how many attestations a draft needs. It does not model the rest of what export needs:
- **Human cost per attestation.** Each one needs the owner role, a 12-500 character source note, the hash of the text the signer saw, the latest draft of a live confirmed question, and a pack that is not yet signed. After that comes sign-off over a digest that includes the attestations. "1 attestation" is one owner action with a typed provenance note. It is not a click.
- **Other gate reasons.**
  - `over_limit`: the probes carry no `word_limit`, so this never fires in the eval.
  - `evidence_removed` and `bad_citation`: they depend on live evidence. They don't fire on this set, as verified above.
  - `not_checked`, `missing_draft`, `no_signoff`, `digest_mismatch`: these are pack workflow and not in the eval.
  None of these change the count, but the eval can't show them.
- **Re-check churn.** `store_check` deletes and rewrites the claim rows. `effective_attestations` drops an attestation when the claim is gone, its span changed, or its verdict is no longer `unsupported`. Any edit plus re-check can therefore need a new attestation, and the judge is not deterministic. BAR2 is measured on one check of one text.
- **Per question, not per pack.** The median is per answer. A real pack with N questions needs the sum, so a median of 1 across 10 questions means about 10 owner attestations per pack.

None of this changes the PASS: BAR2 is defined per draft in EVAL.md. The demo script and any Desk note should still say it plainly.

## Critical issues

None.

## Suggestions (non-blocking)

- **S1 (demo framing, high value).** 5 of 15 invented drafts (S315-19, 20, 27, 28, 30) are stopped only by an attestable `unsupported` verdict. An owner who attests them carelessly exports an invented fact. That is the accepted ADR 0002 trade-off, but the T-315 result write-up should give the split explicitly: 10 hard, 5 attestable. Without it, "15/15 surfaced" reads as "15/15 blocked".
- **S2 (score_attest.py:60-89).** `score()` does not check that the row ids are unique and equal the probe ids, or that `row.expected == probe.expected`. A row file missing honest rows would score BAR2 on a smaller set without warning, and a duplicated id would be counted twice. Make the CLI fail with a non-zero exit when rows and probes don't match. (I checked: T-315 is clean.)
- **S3 (test line 41-44).** The error-row test also passes when the `error_type` branch is deleted, because `blocked_without_claims` catches the row too. Assert `hard_reason == "error:<type>"`, or use `blocked: False` in that fixture.
- **S4 (score_attest.py:87).** The `surfaced == len(invented)` term has no test: with 15 rows, `surfaced >= 15` alone already decides it. Add a 16-row case with one row not surfaced.
- **S5 (run_m3.py:263, existing code).** `on_seeded` skips every `opinion` verdict, including model-decided opinions, which do block in the app. This only affects `seeded_surfaced`, and only by under-counting it (a conservative error). Align it with `claimcheck.blocking` some time.
- **S6.** `hard_block` rows still report `attestations_needed`, for example S315-22 shows "hard, 2". The build note explains this, but the table could print `hard (+2)` to avoid misreading.

## Tests run

`cd app/backend && python -m pytest -q -o addopts="" tests/test_eval_score_attest.py tests/test_tender_claimcheck_t287.py` gave **69 passed, 3 xfailed** (86 s). The known wall-clock flake `test_code_scan_still_linear` (T-305) passed in this run. I accept the full-suite figure from the build note (8787 pass / 1 skip / 46 xf / 1 fail, the T-305 flake) and did not re-run the full suite.
