# Review: p/sme-council-tender-drafting/T-412 (head 132432f6)

Reviewer: reviewer agent, 2026-12-11. Diff: `git diff origin/main...p/sme-council-tender-drafting/T-412` (5 files, +68/-17).

## Summary

Adds `dir="auto"` to free-text elements so Urdu (and other RTL) text lays out right-to-left, closes TESTPLAN L5. Every `dir` sits on a leaf text element, never on a container holding mixed LTR UI:

| Location | Element | Verdict |
|---|---|---|
| `ui.tsx:63` multiline `Field` | `<textarea>` | OK. Empty textarea resolves to LTR; label stays outside. |
| `tender.tsx:379` pack question list | inner `<span>` around the question text only; `<strong>` ref and "Open answer" link stay outside | OK |
| `tender.tsx:442-443` checklist row | `<p>` requirement text, `<blockquote>` source quote | OK. Edit/Confirm buttons are siblings, unaffected. |
| `tender.tsx:686` `AnswerText` | `<p>` | OK. Claim chips are inline children; they follow the paragraph's base direction, which is the intended behaviour. |
| `tender.tsx:739` question card | `dir` is on the inner `<p>`, NOT on `Card` | OK. The card is a container; the text is the only child, so no LTR UI is mis-aligned. |
| `tender.tsx:778` evidence passage | `<blockquote>`; heading line ("E-4 · doc, page 1") stays outside | OK |
| `tender.tsx:801` claim evidence quote | `<q>`; the "E-4" cited ids in the same `<td>` stay outside | OK |
| `tender.tsx:1010` coverage row text | `<span class="block">`; ref link stays outside | OK |

Existing `<bdi>` on claim spans and attention items is unchanged and consistent with this approach.

**375px:** `dir` changes only base direction and alignment, not box sizes, wrapping or widths. No new classes, no flex changes. No layout regression risk for LTR content (resolves to `ltr`, identical to today).

## Evidence

- `npx vitest run`: 12 files, **334 passed**, 0 failed.
- `npx tsc --noEmit`: clean.
- `tender.dir.test.tsx` asserts `getAttribute("dir") === "auto"` on checklist text, source quote, requirement textarea, draft question, answer view, passage, claim quote and answer textarea. Each assertion would be `null` on main, so the tests do fail without the change.
- E2E `tender_export.cjs` L5 not run by reviewer (needs the e2e backend); the change is a straightforward inversion of the old probe and asserts both the nearest `[dir]` ancestor and presence of `auto` on the page.

## Critical issues

None.

## Suggestions (non-blocking)

1. `tender.tsx:443` and `:778`: blockquotes use physical `border-l-4 pl-3`. With RTL content the text right-aligns but the bar stays on the left. Use logical `border-s-4 ps-3` (Tailwind 3.3+) so the bar follows the text. Cosmetic.
2. `tender.tsx:443`: the appended English suffix " (section 2)" lives inside the `dir="auto"` blockquote; in an RTL quote it will render at the visual left end. Acceptable; wrapping the quote in `<bdi>` and the suffix outside would be cleaner.
3. Unit tests don't cover the pack-page question span (`:379`) or coverage text (`:1010`). TESTPLAN does not claim them, so docs are honest, but a one-line assertion each would pin them.
4. E2E: `getByText(/ہماری حفاظتی پالیسی/).first()` may hit the question text rather than the answer, depending on the fixture; the comment says "draft text". Prefer `getByTestId("answer-text")` now that it exists.

## Docs

TESTPLAN L5 row and section 6 accurately describe what is asserted (`dir="auto"`, not `rtl`). Honest.

## Verdict

**PASS**
