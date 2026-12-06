# Review: p/sme-council-tender-drafting/T-314 (slice 1)

Reviewer: reviewer agent, 2026-12-06. Head `b7658d69`, diff `git diff main...b7658d69` (4 files, +27 / -7).
Scope: follow-ups T-312b-review S2 and T-312b-security N1, N2.

## Summary

Small, focused frontend change. All three items are done as described:

- `ATTEST_WARNING` now says "Your account email, this sentence and your note go into the exported Word file", which matches what `export.py` prints (`Signed as true without evidence by {email}` plus `"{claim_span}" (source given: {note})`, lines 164-171). Before this, the warning said "Your name", which was wrong: the header shows the attester's account email, not a name.
- `PREVIOUSLY_ATTESTED` is now "Attested earlier. Check the note still holds before you sign off." The misleading "counts again" wording (S2) is gone.
- Claim spans are wrapped in `<bdi>` in the draft claims table (`tender.tsx:710`), the attestable list and the orphan attestations (`:810`, `:827`), and the opinion list (`:932`). The brief said "checklist", but the checklist page does not render claim spans. The fourth site is actually the Draft page claims table, so coverage is complete: these are the only places `.span` is rendered as text. The other `.span` use at `:583-585` is an index for highlighting, not rendered output.
- Privacy notice (`legal.tsx`) gets a DRAFT paragraph on what an exported file shows.

Evidence:
- Frontend in a scratch worktree at `b7658d69`: `npx vitest run` gave **286 passed (286)**; `npx tsc -b` was clean.
- Do the new tests fail on main? I restored `tender.tsx` and `legal.tsx` from `main` but kept the new tests. Result: **3 failed | 283 passed**, and the failures were exactly the three new or extended tests (the App privacy test, the bdi test and the copy test). So the tests are meaningful.

## Privacy paragraph accuracy (checked against `backend/app/tender/export.py`)

| Paragraph says | export.py actually prints | Verdict |
|---|---|---|
| "names the reviewer" | `reviewed by {so.reviewer_name}` (the name typed at sign-off), line 161 | accurate |
| "shows the signing account's email address" | `signed off in-app by the account {signer_email}`, **or `an account since removed`** if the user row is gone (line 162) | slightly over-states: the email is absent when the account has been removed. This errs on the side of disclosure, so it does no harm |
| owner attesting: "that owner's account email, the sentence and the source note they typed" | `Signed as true without evidence by {email or "an account since removed"}` + `"{claim_span}" (source given: {note})` (lines 167-171) | accurate, with the same "since removed" caveat |
| (implied) only owners sign off and attest | `OWNER_ONLY_SIGNOFF`; the attestation card is owner-only | accurate |

The paragraph does not under-state the identity fields. Two things it does not cover, both outside N2's scope:
- the sign-off date;
- the appendix columns. These carry evidence document file names and supporting quotes (`export.py:207-212`), which may name staff. The "Who processes it" paragraph already says uploaded documents may name staff, but nothing tells the user those quotes travel to the buyer in the file.

`<bdi>` semantics: `data-testid="att-span"` moved from `<span>` to `<bdi>`. Every existing test that queries `att-span`, including the "renders note, claim span and signer strictly as text" XSS test, still passes. `<bdi>` is phrasing content, so it is valid inside `<td>` and `<li>`, and it carries no implicit ARIA role, so the accessibility tree does not change. React still escapes the content.

## Critical issues

None.

## Suggestions (not blocking)

1. **S1, privacy wording for removed accounts** (`legal.tsx`, new paragraph). Add a short qualifier so the notice matches the "since removed" case, for example: "...shows the signing account's email address (or says the account has since been removed)...". Treat it as part of the DRAFT notice wording when the notice is finalised.
2. **S2, appendix disclosure** (`legal.tsx`). When the notice moves out of DRAFT, consider one clause saying the exported file also lists evidence file names and the quoted passages that support each claim. Those passages come from the user's own documents and may name staff.
3. **S3, test coverage of bdi** (`tender.test.tsx`). The new bdi test covers only `att-span`. The draft claims table (`:710`) and the opinion list (`:932`) could lose `<bdi>` in a later refactor without any test failing. Add a cheap assertion, for example that the opinion list `li` contains a `BDI` whose text is the RLO span.
4. **S4, privacy test pins only half the paragraph** (`App.test.tsx:202`). The regex checks the attestation sentence only. A second `toMatch(/signing account's email address/)` would guard the sign-off sentence too.
5. Nit: the copy test asserts what the text must not say (`not.toMatch(/counts again/)`), which is fine for a regression guard. A positive `toMatch(/Check the note still holds/)` would also guard against the hint being blanked.

Verdict: PASS

Must-fix items: none. S1 is recommended before the privacy notice leaves DRAFT.
