# Review: p/sme-council-tender-drafting/T-383 (head 8b3b3400)

Reviewer run, 2026-12-11. Diff `origin/main...8b3b3400`: 5 files, +149/-13. Frontend only (Help/FAQ in `pages/app.tsx`, first-run empty states in `pages/tender.tsx`, tests in `help.test.tsx` and `tender.test.tsx`, build note `T-383-build.md`).

## Verdict: PASS (re-check 1, head 4da8639b; first review was CHANGES)

One FAQ answer gives an incomplete and partly wrong rule for when export unblocks. Everything else checks out. The fix is one sentence.

## Evidence

- `npm test` (vitest run) in `app/frontend` of the worktree: **8 files, 297 tests passed**.
- `npm run build`: OK (index 0.49 kB, JS 296.93 kB / 89.09 kB gzip, CSS 16.01 kB).
- `python3 ../scripts/check_built_html.py dist/index.html`: ok. Working tree clean after the build.

## Claims I checked against the code and docs

| FAQ / empty-state claim | Source | Result |
|---|---|---|
| Attest note "at least 12 characters" | `routes/tender.py:635-649` `attest_note`: 12 to 500 visible chars, at least 3 letters, one line | Correct. It leaves out the 500 cap and the 3-letter rule, but the server's error message gives both |
| "Contradicted and not-checked sentences can never be attested" | `routes/tender.py:812-814` (409 unless verdict == `unsupported`); `gate.py:116` `counts_as_attested`; LIMITS.md; DESIGN 4.5 | Correct |
| Only the owner attests or signs off | `attest_claim`, `sign_off`, `reopen` all `Depends(owner)` | Correct |
| Email and note go into the Word file | `export.py:163-165` header lists each attestation with the signer's email and note | Correct |
| Editing or re-running the check cancels the attestation | `export.py:117-121` (hash and span must match); `claimcheck.py:5252` re-check deletes the claim rows | Correct. Matches `ATTEST_WARNING` in the app |
| Signing locks the answers and the checklist; "Reopen for edits" cancels sign-off | `routes/tender.py:400,429,567,763,804` `pack_locked`; `reopen_signed_pack` voids the sign-off | Correct |
| Tender files: PDF/.docx; evidence: PDF/.docx/.txt; scanned PDFs refused | `ingest.py:25-34` (`unsupported_tender_type`, `image_only`); `accept=` at `tender.tsx:239,308,566` | Correct |
| 7 steps; the tool never submits | SPEC section 2 | Correct |
| Will not claim compliant or "will score well"; tested only on made-up tenders | SPEC Won't; EVAL amendment 2026-11-28 (T-194, synthetic packs); LIMITS | Correct |
| Sample data: Harrowmere, one pack, hand-typed checklist, offline scripted recordings, no AI | `routes/tender.py:76-86`; existing EvidencePage copy | Correct |
| Evidence soft-delete kept up to 90 days, longer while an exported pack cites it | `maintenance.py:19,49,52-71` | Correct as designed. It depends on the purge job being scheduled, which is not deployed in this demo |
| "Confirm before any drafting" (checklist empty state) | `routes/tender.py:507,518` `not_ready` "Confirm the checklist first." | Correct |
| UI labels named in the text ("Find the requirements", "Draft the answers", "Check the claims", "Start a new pack" below, "Add evidence" above, "Coverage and sign-off", "Attest this sentence") | `tender.tsx` | All exist and sit where the text says |
| No prices | grep of the diff; `help.test.tsx` asserts there is no £, "price" or "per month" | Correct |

## Critical issues

### C1. "Why is my export blocked?" gives an incomplete unblock rule and implies an edit alone clears a flag
`app/frontend/src/pages/app.tsx`, the "Why is my export blocked?" entry (in the diff, the 4th item of "How it works").

Text: "Export stays blocked until every flagged sentence is supported, edited, deleted or attested, and the owner has signed off."

What `gate.export_allowed` (`app/backend/app/tender/gate.py:136-183`) actually does:
- It also blocks for `missing_draft` (a confirmed question with no draft), `not_checked` (no claim check on the current text), `over_limit` (over the word limit), `evidence_removed` (cites a deleted passage), `bad_citation`, `not_confirmed` / `pack_not_ready`, `no_questions`, `statement_changed` and `digest_mismatch` (something changed after sign-off).
- Editing a flagged sentence does not unblock it. The edit makes a new version with no check (`not_checked`), so the user has to run "Check the claims" again.

Why it matters: the brief's main bar is that every factual claim matches the code. "Until A and B" tells the user that A and B are enough. A user whose sentences are all fixed and who has signed off can still be blocked by an over-limit or undrafted answer, which this answer says should not happen. "Edited" leaves out the re-check step that the gate requires. The next sentence ("The Coverage and sign-off page lists what is in the way") softens this but does not correct it.

Fix (suggested wording): "Export stays blocked until every question has a checked answer within its word limit, every flagged sentence is fixed and re-checked, deleted, or attested, no cited evidence has been removed, and the owner has signed off on the current answers. The Coverage and sign-off page lists exactly what is in the way." Keep the fails-closed sentences that follow. Add a test asserting the new wording (for example, that it mentions the word limit and the re-check).

## Suggestions (not blocking)

1. **Owner-only sample data.** `POST /api/sample-data` is `Depends(owner)`, and EvidencePage shows the button only to owners. The `packs-empty` box (`tender.tsx` ~line 216) and the FAQ "What is the sample data?" tell every user the button is there, so a member will look and not find it. Add "(account owner only)".
2. **Attest FAQ wording.** "The account owner can fix or delete it, or attest it" reads as though only the owner can fix or delete. Members can edit drafts too. Suggested: "Anyone can fix or delete it; the account owner can also attest it…".
3. **Kill switch.** If `ATTESTATION_ENABLED=false`, the attest answers are wrong. It defaults to on, so this is fine for the demo. Worth a note in `NEXT.md` if the flag is ever turned off.
4. **Files and limits.** Consider adding the 60-pages-per-file cap (`ingest.py` `too_many_pages`), since the group is titled "limits".
5. **`coverage-empty-drafts` edge.** `c.rows.every(r => r.kind !== "question" || !r.answered)` is also true when the checklist has only pass/fail items and no questions. "No drafts yet" is then slightly off, because there is nothing to draft. This is rare and harmless.
6. **Accessibility.** The heading order is fine: Card renders an `h2`, and the new headings are `h3`. On `<section aria-label=…>` with a visible `h3`, prefer `aria-labelledby` pointing at the `h3` so the name is not written twice. Minor.
7. **Tests.** They check behaviour (test ids, headings, links, text) and the no-price rule. Good. The `getByText` question loop would also pass if answers were swapped between questions. That is acceptable for static copy.

## Security / performance
Static copy and conditional rendering only. No new requests, no `dangerouslySetInnerHTML`, no secrets. The built-HTML CSP check passes. Nothing to flag.

## Re-check 1 (head 4da8639b, 2026-12-11)

Builder commits f1ae2d76 and 4da8639b. Diff `b236f800..4da8639b` touches `app.tsx`, `tender.tsx`, `help.test.tsx` and `tender.test.tsx`.

- **C1, fixed.** The new "Why is my export blocked?" answer names: a checked answer for every question (`missing_draft`, `not_checked`), the word limit (`over_limit`), flagged sentences fixed and re-checked, deleted, or attested (`claims_blocked`), cited evidence not removed (`evidence_removed`), and sign-off on the current answers, with "sign off again" if anything changes after sign-off (`no_signoff`, `digest_mismatch`, `statement_changed`). That matches `gate.export_allowed` (`gate.py:136-183`). It leaves out `not_confirmed`, `bad_citation` and `no_questions`, but it ends with "The Coverage and sign-off page lists exactly what is in the way", which is now framed as the full list. Acceptable. Fixing by editing now says to run "Check the claims" again. A new test asserts the word limit, re-check and sign-off-again wording.
- **S1, fixed.** The FAQ and the `packs-empty` box now say the account owner uses "Try with sample data". This matches `POST /api/sample-data` `Depends(owner)` and the owner-only button. "(while it is empty)" matches the button sitting in the empty-library branch. Tests added.
- **S2, fixed.** The attest answer now reads "Anyone on the account can fix or delete it. The account owner can also attest it."
- **S4, fixed.** "At most 60 pages (Word and text files count about 4,000 characters as a page)" matches `config.upload_max_pages = 60`, `ingest.py` `too_many_pages` and `parse_worker.py:333-345` (`CHARS_PER_PAGE = 4000`). Word files with explicit page breaks count real pages, which "about" covers.
- **S6, fixed.** Each section now uses `aria-labelledby` pointing at its `h3` id (help-how-it-works, help-files-and-limits, help-your-data). The test checks every section resolves to an H3.
- Unchanged, as expected: S3 (kill switch), S5 (pass/fail-only coverage edge), S7. None of them block.

Evidence: `npm test` passed all **299 tests in 8 files**. `npm run build` succeeded. `check_built_html.py dist/index.html` is ok. The working tree was clean.

**Re-check 1 verdict: PASS.**
