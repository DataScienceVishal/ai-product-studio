# T-312b security and privacy gate: attestation tick UI (slice 2)

- Diff: `git diff main...origin/p/sme-council-tender-drafting/T-312b` (head `da2ef3ae`). Files: `app/frontend/src/pages/tender.tsx`
  (AttestationsCard, types, `attestNoteProblem`), `pages/tender.test.tsx`, `app/backend/app/routes/tender.py` (one condition in
  `coverage`), `tests/test_tender_t312.py` (one test), `T-312b-build.md`.
- Reviewer: security agent, 2026-12-03. Read-only, in a detached worktree at `/tmp/claude-0/sec312b`.
- Ran on the branch: `npm ci`, then `npx vitest run src/pages/tender.test.tsx`: **77 passed**. `npx tsc -b`: clean.
  `npm audit --omit=dev`: **0 vulnerabilities**. No dependency files changed, so the backend `pip-audit` result from
  T-312 still holds. A grep of the diff for keys, tokens and passwords found nothing.

## Verdict: PASS (no blocking findings; two low follow-ups, one info)

## Section results

| Section | Result | Evidence |
|---|---|---|
| XSS / unsafe rendering | PASS | `note`, `span`, `signer_email`, `ref` and the server's error messages are all plain React children: `<span data-testid="att-note">{a.note}</span>`, `{it.span}`, `{a.signer_email}`, `<Alert>{problem.msg}</Alert>`. A grep of `src/` for `dangerouslySetInnerHTML` and `innerHTML` (tests excluded) finds nothing. `created_at` goes through `new Date(...).toLocaleDateString`. The link is `/draft?id=${it.requirement_id}`, and its value is a server UUID string, so it cannot become a `javascript:` URL. |
| Bidi and control characters in shown text | PASS with N1 | Notes: the backend `attest_note` refuses C0, DEL, Cf, Zl and Zp (S2 fix), so a stored note cannot carry bidi overrides or zero-width padding. The client mirror is stricter (`\p{Cc}` also covers C1), which only blocks more. The server stays authoritative. Spans are draft sentences, and draft text is not Cf-filtered (`textsafe._TEXT_BAD` covers control characters only). So a span can carry an RLO, for example from an AI draft steered by a tender document. Its effect stays inside the `<li>` line (`ref: span`). The attested-by and note lines are separate block elements and are not affected. The opinions screen already renders spans the same way. See N1. |
| Auth gating (client vs server) | PASS | The UI gate is cosmetic. `owner={!isMember}`, and `isMember = !!me && me.user.role !== "owner"` is the same mapping sign-off uses, so a missing `me` shows the owner controls. The server is the real gate: attest, DELETE-withdraw and POST-withdraw all use `Depends(owner)` (routes/tender.py:776, 842, 850), and `test_member_gets_403_and_nothing_is_written` covers them. A 403 shows the owner-only text. Attest is hidden when the pack is signed, and the server also refuses it with `pack_locked` (409). |
| CSRF / headers on the new calls | PASS | Both calls use the shared `api()` client (`api.ts:61`). It sends same-origin credentials, `X-Requested-With: fetch` and JSON Content-Type. The global `CsrfGuard` covers POST and DELETE (T-312 gate). No new raw `fetch`, and no header or CSP changes. |
| Path / URL injection | PASS | `packId` comes from `queryId()`, and `CoveragePage` renders the view only when `UUID.test(id)` passes (tender.tsx:841). `claim_id` and attestation `id` come from the server. The backend parses all path params as `uuid.UUID`. |
| Info leak to members | PASS | Members see the same coverage read as before. The new fields (`attestable`, `attestations`, `attestation_enabled`) are tenant-scoped (T-312 gate) and shown read-only. The backend change (`r_.kind != "question"` gives `continue`) only removes entries. |
| PII: signer email shown to members | PASS (acceptable) with N2 | Same-tenant members already see every member's email and role through `GET /api/team` (`Depends(current)`, routes/team.py). The sign-off flow already prints the signer's account email into the buyer-facing file. The privacy notice DRAFT lists "the email addresses and roles of your team". So showing the attesting owner's email to their own team adds no exposure. No email or note appears in logs (T-312 gate). |
| Privacy notice / transparency | Low follow-up (N2) | See N2. |
| Secrets / dependencies | PASS | None in the diff. npm audit: 0. |

## Findings

### N2 (low): the in-app warning says "name" but the export prints the account email, and the privacy DRAFT still lacks the attestation line
`ATTEST_WARNING` (tender.tsx) says: "Your name and this note go into the exported Word file." But the export header groups
attestations by the signer's **account email** (`tender/export.py:165-168`). Sign-off has an explicit `EMAIL_IN_EXPORT`
notice, so attestation should match it. The privacy notice DRAFT (`pages/legal.tsx`) still does not say that the attesting
owner's email and free-text notes are printed in exported files, which go to third parties (buyers). The build note lists this
under "Not done". Fix: change the warning to "Your account email and this note are printed in the exported Word file, so anyone
who receives it will see them." Add one DRAFT line to the privacy notice (marked DRAFT, not legal advice).

### N1 (low/info): wrap AI- or user-derived spans in `<bdi>` (or `dir="auto"`)
A span holding an unterminated RLO or LRI reorders the rest of its own line on screen. It cannot reach the signer and note
lines, and it is not script execution. It does make the "what am I attesting" text spoofable, though, and this is the
screen where the owner makes a legal-weight statement. Fix: render `span` (here and in the opinions list) inside `<bdi>`.
Better still, strip or flag Cf bidi controls in claim spans when the check stores them. This is not a regression: the existing
opinions list has the same behaviour.

### Info: the "Previously attested" hint is a heuristic
The N2 caveat in the build note: the hint shows for any attestation that was present when the screen opened. That is a UX
precision issue, not a security one, and it errs towards prompting a re-check.

## Board tasks (for the Studio Lead)
- T-312 follow-up N2: correct the attestation warning to say "account email", and add the attestation disclosure DRAFT line to the privacy notice.
- T-312 follow-up N1: isolate claim spans with `<bdi>` on the coverage screen; consider Cf filtering of claim spans.
- Still open from the T-312 gate: S4, S5, S6.

Nothing is exposed and the branch is not deployed, so no urgent ping is needed.
