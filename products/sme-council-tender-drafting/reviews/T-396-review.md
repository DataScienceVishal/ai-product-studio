# Review: T-396 part 1 (B-2 question labels, B-1 Coverage at 375px)

Branch `p/sme-council-tender-drafting/T-396`, head 55919866, diff `origin/main...55919866` (6 files, +87/-9).
Reviewer, 2026-12-11.

## Verdict: PASS

## Summary

- B-2: `gate.qlabel()` replaces `r.id` in the six per-question reasons of `export_allowed`. `GateReq` gains `ref`, `seq` and `text` as defaulted trailing fields, so every existing positional caller still works (tests in gate, t312 and caps_t253 build `GateReq(id, kind, status, limit)` unchanged). There is a single production constructor, `export.gate_inputs`, and both the Coverage GET and the sign-off POST reach it (`claimcheck.load_gate_inputs` calls `_export.gate_inputs`), so the UUID is gone from every user-facing path.
- B-1: the table wrapper is now a labelled, focusable `role="region"`. The table has `min-w-[34rem]` (544px, wider than 375px), so it scrolls inside `overflow-x-auto` instead of being clipped, and a hint marked `sm:hidden` tells the user to swipe sideways.

## The label cannot change whether something blocks

- Every reason is still `"<fixed code>: ..."`. `reason_codes()` (gate.py:198) splits on the first `:`, and the label only appears after that colon. A `:` or `;` in the question text therefore cannot change a code. `BLOCKING_CODES` and `allowed` depend only on codes, and every reason is still appended under exactly the same conditions as before. The diff changes only f-string contents.
- `drafts_digest` (gate.py:132) hashes `id|kind|word_limit|draft hash` and does not read the new fields. Existing sign-offs stay valid, and editing a question's text does not newly invalidate one.
- Data integrity: `Requirement.ref` is `String(40) NOT NULL default ""`, `seq` is `Integer NOT NULL` and `text` is `Text NOT NULL` (tender_models.py:88-91). None or missing values cannot reach `qlabel`. Even so, `seq=0`, empty ref and empty text all fall back cleanly, ending at `r.id` when nothing else exists.
- Length: the title is capped at 50 characters after collapsing whitespace, plus `...`. The ref is capped at 40 by the column. That gives at most about 110 characters per label.

## Injection and escaping

- UI: reasons are shown only as React text nodes (`tender.tsx:1005,1015`, `<li>{reasonText(r)}</li>`), which React escapes. The frontend has no `dangerouslySetInnerHTML`.
- .docx: reasons are never written into the document. `ExportRefused` is raised before rendering, and route 889 returns them only as a 409 JSON message.
- Prompt: no code passes reasons to a model.
- Quotes in a question's text are shown as-is, for example `("He said "x"")`. This is cosmetic only.

## Evidence (tests run in this review)

- Backend (Postgres at localhost:5432, `tender_test`): `pytest tests/test_tender_t396.py test_tender_gate.py test_tender_t312.py test_tender_caps_t253.py test_tender_review.py test_tender_export.py`: **196 passed**, 0 failed.
- Frontend: `npm ci && npm test`: **8 files, 301 passed**. `npm run build` ok. The CSS contains `min-w-\[34rem\]`. `check_built_html.py frontend/dist/index.html` reports "no inline script, style, event handler or javascript: URL" (CSP ok). The diff adds no `style=`.
- No other test, e2e script or fixture matches on the old `question <uuid>` text. `tests/e2e/tender_refusal.cjs` checks only "Sign-off is not possible yet" and "checked".

## Critical issues

None.

## Suggestions (non-blocking)

1. Duplicate React keys (`tender.tsx:1005,1015`, `key={r}`). Before this change the UUID made every reason unique. Two questions that share a ref and the same first 50 characters, for example sub-parts both extracted as `4.4`, now give identical `missing_draft` strings. React then warns and may drop or repeat an item. Use `key={i + r}`, or put the seq in the label when refs collide.
2. Add a test that pins the invariant: question text containing `: `, `;` and `"` produces the same `reason_codes` and the same `allowed` value as an empty text. Today this holds by construction but nothing tests it.
3. `words[:50]` cuts by code point, so it can split an Indic grapheme cluster (a combining mark). The result is cosmetic only, but cutting at the last space before 50 characters would read better.
4. The frontend B-2 test only checks that the client passes the server's text through. The real coverage is in the backend tests. That is fine; just note it.
5. B-1 has not been checked in a real browser at 375px (NEXT says so). The code is sound: a 544px minimum width inside an `overflow-x-auto` region. Fold a 375px screenshot into the next e2e or bug-hunt pass.
