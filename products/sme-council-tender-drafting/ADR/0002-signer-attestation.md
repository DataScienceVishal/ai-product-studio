# ADR 0002: Signer attestation of `unsupported` claims

- Status: accepted by the studio lead (run 8df0, 2026-12-03, `state/DECISIONS.md` 14:28Z), reversible. Task T-312. Needs reviewer and security PASS before merge.
- Amends: `DESIGN.md` 4.5 ("no override"), `EVAL.md` (demo bar, dated entry 2026-12-03).

## Context
- The export gate blocks on any claim that is not `supported`. DESIGN 4.5 said there was no override.
- Honest drafts kept dead-ending on `unsupported` claims: the honest false-block rate on fresh sealed sets was **11, 8, 7, 8 of about 15** across four rounds of rule patches (T-293 series). Closed allowlists of opinion and gap shapes did not generalise to new wording.
- Two attempts to relax the gate by rule leaked invented claims and were dropped: T-308 (55 of 78, then 22 of 28 adversarial sentences leaked) and T-309 (117 invented rows exported on the branch).
- Failing closed is correct, but a draft the signer knows to be true (the firm really has 40 staff, in the payroll export) cannot be exported at all.

## Decision
- The **account owner** may attest a claim whose verdict is exactly `unsupported`, giving a **source note** (trimmed, 12 to 500 characters, at least 3 letters, one line; for example "Payroll export Nov 2026").
- The attestation is stored in `claim_attestations` (tenant scoped, pack, claim, draft, the draft's `text_sha256` at attest time, claim span, signer, note, `created_at`, `voided_at`, `voided_by`). Soft-void only; no code deletes a row.
- Routes: `POST /api/packs/{id}/claims/{claim_id}/attest`, `DELETE /api/packs/{id}/attestations/{aid}` and `POST .../withdraw`. Owner only (member 403 `forbidden`, other tenants 404), per-tenant rate limit, audit log line like sign-off. The coverage read lists `attestations` and the `attestable` claims.
- Refused with 409: verdict not `unsupported` (`claim_not_attestable`), draft not the latest of its question (`draft_not_latest`), draft text hash changed or differs from the hash the signer saw (`draft_changed`), pack signed or exported (`pack_locked`), already attested, switch off.
- Gate: `GateClaim.attested` is set by the loader only for a non-voided attestation whose hash equals the current draft hash, on the latest draft, for a claim row with the same span. `export_allowed` stops counting a claim toward `claims_blocked` only when `verdict == "unsupported"` and `attested`.
- Sign-off digest: every attestation that counts is part of `drafts_digest`. Attesting or withdrawing after sign-off gives `digest_mismatch`. With no attestations the digest equals the old value, so existing sign-offs stay valid.
- Export header: "Signed as true without evidence by {email}: N sentence(s)", then each sentence with its source note.

## What still hard-blocks (attested or not)
`contradicted`, `unchecked`, any unknown verdict, `opinion` not decided by a rule, `bad_citation`, `evidence_removed`, `over_limit`, `not_checked`, `missing_draft`, `no_signoff`, `statement_changed`, `digest_mismatch`, pack not in an exportable state.

## Options considered
- A. Keep patching rules. Rejected: five rounds, no convergence, two leaks.
- B. Signer attestation with a note (chosen). Every invented claim still surfaces to a named human; catch rate (15/15 invented claims surfaced) is unchanged because the claim check still flags them.
- C. Drop auto-block. Rejected: removes the demo's headline protection.

## Risks and mitigations
- **Rubber-stamping:** an owner could attest everything. Mitigations: a required per-claim note with content rules; owner only; the export header names the signer with a count and the body's disclosure table prints each attested sentence and note (T-313b: moved out of the repeating header), so the buyer-facing file is not silent; the digest binds attestations to the sign-off; attestation dies on any edit of the text. Not mitigated: nothing checks that the note is true. The product's statement already makes the firm responsible for every sentence.
- **Stale attestation after re-check:** a re-check replaces claim rows, so the attestation matches no claim and counts for nothing; the owner must attest again. Fail closed, at the cost of rework.
- **Note quality:** the content rule (3 letters, 12 characters) is a speed bump, not proof.
- **Eval:** the honest-block bar is retired for the demo and replaced (EVAL amendment); invented-claim surfacing must be re-measured on a fresh sealed set.

## How to revert
Set `ATTESTATION_ENABLED=false` (environment, read at start). The routes return 409 `attestation_disabled`, the loader, digest and gate ignore every attestation, and the coverage read shows `attestation_enabled: false`. Rows are kept. Full removal: migration 0020 downgrade drops the table (destructive: loses the audit rows).

## Amendment 2026-12-03 (T-316, run b110)
- Rule 6 used to mark every sentence that no model claim covers `unchecked` (hard). On sealed set T-315 this hard-blocked 2 of 15 honest drafts on pure intent sentences ("Our approach is to keep reporting plain and regular.").
- Now an uncovered sentence that cites **nothing** and holds **no fact trigger** (`fact_triggers`: digit, £, %, year, accreditation code, capitalised name run; gap markers blanked) is `unsupported`, decided by rule, reason `UNCOVERED_FACT_FREE_REASON`. It still blocks until the owner attests it with a source note, and it is printed in the export header like any attested sentence.
- Unchanged and still hard: uncovered sentences that cite something or hold any fact trigger, partial-clause and uncovered-facts `unchecked`, and the list above.
- Known risk: a worded commitment with no digit ("We guarantee an emergency response within one hour at no extra cost.") is now attestable, so the named signer is the only barrier for it, as for any `unsupported` claim. Revert: restore the `unchecked` verdict in that one branch, or set ATTESTATION_ENABLED=false.

## Amendment 2026-12-03 (T-318, security S2/S3/S4 of T-316)
- The T-316 branch (uncovered, uncited sentence the model skipped) is narrowed by `claimcheck.t318_hard`. After NFKC, Cf removal and markdown-emphasis stripping, the sentence stays hard `unchecked` if it holds any of: a `_COMMIT_CLAUSE` hit, an absolute (`_has_absolute`), an `OPINION_NEVER` word ("without having to" and "without needing to" are let through), a number word (two..twenty, tens, hundred, thousand, million, half, dozen, per cent, hyphenated forms, and "one" when it counts something), a commitment or credential verb (guarantee, hold, held, registered, accredited, certified, vetted, approved, insured, rated, employ), a lower-case public-body word (borough, county, district, Ofsted, NHS, ...), a capitalised word that does not open the sentence, a 2+ letter acronym, a non-ASCII `No`/`Nl`/`Nd` character, any Cf character in the raw text, or a figure/commitment inside a `[NEEDS FIRM INPUT: ...]` marker. Marker prompt wording alone ("preferred format for sample monthly reports") does not count.
- Rule 6's "No claim covered the facts" check now also reports a sentence whose facts only appear after the same normalisation (zero-width splits, markdown, non-ASCII digits). It only tightens.
- Honest cost on the T-315 replay (`python -m eval.replay_t318`): honest hard blocks 0, BAR1 15/15, BAR2 median 0 (same as T-316).
- Known risk that remains: the predicate is a deny-list. A worded fact in a sentence the model skipped that uses none of the listed words (a lower-case body or a number phrase not listed, e.g. a spelled-out year, a non-English word) is still attestable. The signer, the attestation warning and the export header remain the barrier. Revert: drop the `t318_hard` call in rule 6.

## Amendment 2026-12-04 (T-328, L3 of the T-321 security review)
- The rules pass has pre-existing regex slow paths (M1 to M3, L1, L2 in the review). `check_draft` now runs `apply_rules` through `apply_rules_guarded`: a child process from a forkserver context with a 10 s limit (`RULES_TIME_LIMIT_S`), killed and reaped on overrun. A timeout, child crash, non-zero exit or garbled result fails closed: every non-empty sentence comes back `unchecked`, so `blocking()` is true and the pack cannot pass the gate. Plain `apply_rules` is unchanged (eval harnesses).
- Known risk that remains: the child still burns up to the limit of CPU per draft before it is killed, so a hostile draft costs up to 10 s of one core per check. The regex fixes (M1 to M3) are what remove the cost.

## Amendment 2026-12-14 (T-313b, follow-ups of the T-312 and T-313 reviews)
- **Header and disclosure (S1).** The Word header (repeated on every page) keeps one line per signer: "Signed as true without evidence by {email}: N sentence(s), listed in the disclosure section". The sentences, signer and source notes are in a table under the heading "Disclosure: sentences signed as true without evidence", after the answers and before the claims appendix. There is no other export format. The section is absent when nothing is attested, so a file without attestations is unchanged.
- **Superseded, not just withdrawn (S3, security S4).** Migration 0023 adds `claim_attestations.void_reason`. A person's withdrawal sets `voided_by` and `void_reason = 'withdrawn'` (earlier voided rows are backfilled as withdrawn). A re-check (`store_check`) and a new draft version (`save_version`) void the still-active attestations of the replaced drafts with `void_reason = 'superseded'` and `voided_by` NULL. Gating does not change: such a row already counted for nothing. It also frees the active unique index, so the claim can be attested again. Downgrade drops the column only.
- **Removed signer (S6): intended.** An attestation still counts after its signer's account is removed (`signer_user_id` goes NULL by `ON DELETE SET NULL`); the disclosure table and header then say "an account since removed". This matches the sign-off precedent (the sign-off header does the same). The audit trail keeps the note and the sentence; only the name is gone.
- **Revert and packs left `ready` (S5).** A pack that became `ready` through attestations stays `ready` after a restart with `ATTESTATION_ENABLED=false`, while sign-off then returns 409 `export_blocked` (the gate ignores attestations): fail closed, but the status label is misleading until the pack is checked again or an answer is edited (both re-judge it). Revert steps: (1) set the flag off and restart, (2) tell owners that `ready` packs need a re-check, (3) a pack already signed off with attestations returns `digest_mismatch` and `claims_blocked` on export until reopened and re-checked. Lazy re-judging on the coverage read was not built: a GET that changes status is a side effect we avoid, and the screen's export reasons already show the block.
- **Attest note (T-313 review lows).** Visible characters count each base character once plus at most one combining mark (Mn, Me) after it, so short Thai, Tamil and Devanagari notes pass while mark padding does not. Private use (Co), unassigned (Cn) and surrogate (Cs) code points are refused with the other control and format characters. Only a violation of `uq_claim_attestations_active` is reported as 409 `already_attested`; any other integrity error is logged by name and raised.
