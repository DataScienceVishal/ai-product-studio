# T-443 slice 2 (F-9): flag-first review with one-click fixes

Branch `p/sme-council-tender-drafting/T-443-f9`. Frontend only: no backend, claim-check or gate change. The server stays authoritative (the fix saves through the existing `PUT /api/requirements/{id}/draft` with `base_version`, and the new version is unchecked until the user presses Check the claims).

## What changed
- Draft page: a "To review: N sentence(s)" card above the draft/passages grid. Each item: the sentence (flagged span underlined), verdict badge, reason, evidence quote, and "Remove this sentence" / "Rewrite this sentence" (inline field prefilled with the sentence, Save / Cancel). Hidden when the pack is signed/exported or the whole draft is being edited. Errors use the existing `problem` Alert. Opinion claims are not listed.
- After a fix: info line "Fixed sentences are re-checked when you press Check the claims." (no auto-run). Focus moves to the card heading region.
- Adjustment: the server clears the claims for a new version, so after one fix the other flagged sentences would vanish. The page keeps the other flagged claims from the last check (matched by text, dropped if the text no longer contains them) until a fresh check arrives. This lets the user fix all flagged sentences, then run one check.
- Claims table: supported rows are in a closed `<details>` "N supported claims (no action needed)"; flagged and opinion rows stay in the main table. `data-verdict` attributes unchanged.
- Next answer to review: coverage loaded quietly (a failure shows nothing). "Next answer to review (N left)" link (next flagged by seq, wraps round) or "No other answers have flagged sentences." Pack page: "Review flagged sentences (N)" (N = flagged sentences in the pack) links to the first flagged answer; only when N > 0. `DraftPageView` is keyed by id so navigating answer to answer resets state.
- Pure exported helpers in `tender.tsx`: `sentenceAround`, `removeSentence`, `replaceSentence`, `blockingCount`, `flaggedRows`, `nextToReview`.
- Accessibility: aria-labels "Remove this sentence: <first 60 chars>" (and Rewrite / Save the rewrite), `dir="auto"` and `<bdi>` on user text, wraps at phone width, textarea has a label.

## Files
- `app/frontend/src/pages/tender.tsx` (helpers, DraftPageView, PackPageView)
- `app/frontend/src/pages/tender.f9.test.tsx` (new, 36 tests)

## Tests (final tree, app/frontend)
- `npm test`: 13 files, 415 tests passed (379 before plus 36 new; one existing App.test case failed once in a full run and passed on rerun and on the stash baseline, so it looks flaky and is unrelated).
- `npx tsc --noEmit`: clean. `npm run build`: OK.
- E2E (`app/scripts/e2e.sh`): not run here, it needs Postgres and the backend venv, neither present in this session. Selectors the browser tests use on the draft page (`tr[data-verdict=...]`, `mark[data-verdict=...]`) are unchanged, and supported rows are still in the DOM (inside a closed details), so `tender_limits.cjs` should still pass. Worth running once in CI.

## Limits
- Sentence finding: first `indexOf` of the span, then widened to `. ! ? ؟ । 。！？` (plus closing quotes and `[E-n]` markers after the stop) or a newline. Abbreviations in a short list (e.g., i.e., Ltd, No., Dr, Mr, St, vs, approx...) and capital initials ("J. Smith") are not sentence ends; others (and stops inside quotations) are, so a sentence may be cut short. The user sees the exact sentence before saving, and the re-check catches mistakes.
- If the span appears twice, the first occurrence is used (same as the highlighting).
- Removing the only sentence would leave an empty answer: refused with a message.
- Carried flags are not re-validated by the server until the next check; they only drive what is shown.

## Review time saved (estimate)
The walkthrough put reading the answers at ~2,300 words (about 9-10 min at 250 wpm for careful reading) plus the claims table scan and manual edits. With the card the user reads only the flagged sentences (about 1 per answer, ~25 words each, so ~10 questions = ~250 words, about 1-2 min), decides remove or rewrite in one click (~15-20 s each instead of Edit, find, retype, save at ~60-90 s), and jumps answer to answer with the next link (saves ~5 s of navigation each). Rough saving 8-12 minutes of the ~30, leaving about 18-20 minutes. It does not reach the 10-minute bar alone: the remaining time is the checking runs, waiting, and reading the opinion list at sign-off. This is a reasoned estimate, not measured.

## Review round 1 (reviews/T-443-f9-review.md): changes
- B1: sentence rules narrowed. Labels ("Appendix A.", "Plan B.", "Lot C.", about 40 label words) are not initials. Soft abbreviations (no, min, max, st, est, co, ref, fig, etc, inc, ltd, plc) suppress the stop only when the next word starts lower case or with a digit, so sentence-final "min." / "no." / "Ltd." end the sentence. One-click Remove/Rewrite is not offered, with a plain reason and Edit as the way forward, when the wording occurs more than once in the text or the sentence range overlaps any other claim's span (supported ones included). Regression tests for every row of the reviewer's probe table.
- B2: Edit-save and Redraft clear carried claims. Carried claims now hold all claims of the last check and are filtered at render to those whose text is still in the answer. Tests: second fix uses new base_version and carries the rest, Edit clears, Redraft clears, missing text dropped.
- Non-blocking taken: 409 reloads draft, claims and coverage (item 2); one-click buttons stay disabled until the fixed version has loaded (item 1); empty heading now says the version is not checked (3); the card is hidden until pack status has loaded and on signed/exported packs (4); the next-answer link refreshes after a check (5); the focus region is named via aria-labelledby (part of 8).
- Skipped: 6 (attested claims still counted as flagged and a fix cancels the attestation), 7 (carried items not underlined in the draft text), Cancel returning focus to the Rewrite button, a test for the next-link refresh after a check, E2E run (no Postgres or backend venv here).
- Counts on the final tree: npm test 13 files, 425 tests passed (415 before plus 10 new); tsc clean; build OK.
