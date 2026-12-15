# Review: p/sme-council-tender-drafting/T-443-s3 (3c4cea85)

Reviewer, 2026-12-15. Diff vs origin/main (97614827): `app/frontend/src/pages/tender.tsx` +10 logic/+10 JSX, new `tender.t443s3.test.tsx` (73 lines), `reviews/T-443-s3-build.md`. Backend untouched.

## Evidence (exact branch tree, detached worktree)

- `npm ci`: exit 0
- `npx vitest run`: 18 files, 554/554 tests passed
- `npx tsc --noEmit`: exit 0
- `npm run build`: exit 0 (index JS 337.86 kB, gzip 101.93 kB)

## Summary

`reusableNotes()` sorts the pack's attestations newest first, cleans each note with `cleanAttestNote`, keeps only those where `attestNoteProblem` returns null, removes duplicates and stops at 3. The attest form shows each note as a `type="button"` "Use: <note>" button. Clicking one only runs `setText(n); setProblem(null)`. Submitting still goes through `submit()`, which re-runs `attestNoteProblem(text)` and posts `cleanAttestNote(text)`. Attestation is not weakened.

## Checks against the intent

- **No canned reasons:** the notes come only from `c.attestations` for this pack. There is no preset list.
- **No auto-submit:** the buttons are `type="button"` with no `api` call. The test confirms 0 POSTs after a click.
- **Only valid notes:** filtered by the same `attestNoteProblem` used at submit. If the user edits a filled note, submit validates it again.
- **XSS:** the note is rendered as a React text child, and as `title` and `aria-label` attributes. All of these are escaped. No `dangerouslySetInnerHTML`.
- **Ordering and dedupe:** unit test covers newest first, duplicates, the cap of 3 and invalid notes being dropped. Deduping also keeps React keys unique.
- **Accessibility:** `aria-label` holds the full note. The visible text is the same string, truncated with CSS. The group has a visible text lead-in.
- **State across packs and claims:** `earlier` is worked out on each render from the current coverage response, so no state is kept. Opening another claim's form resets `text`. A withdrawn attestation leaves `atts` after reload, so its note is no longer offered.
- **Confirm step (builder's question):** the attest submit path (`submit`, ~line 1424) has **no** `window.confirm`. Only withdraw, reopen and redraft use one. So the "still needs submit" test does cover the real flow: a click gives 0 POSTs, an explicit submit gives 1 POST. No missing confirm coverage.

## Critical issues

None.

## Suggestions (non-blocking)

1. `tender.t443s3.test.tsx` "attesting still needs the explicit submit click": the body assertion `toBe(field.value || "Payroll export Nov 2026")` is partly circular. Assert the literal `"Payroll export Nov 2026"`. Also, `await findByLabelText(...).catch(() => null)` resolves at once and doesn't wait for anything meaningful. Replace it with `await waitFor(() => expect(posts(m)).toBe(1))`.
2. The `reusableNotes` doc comment and the build note say "the signer's own earlier words". The code actually offers notes from any signer in the pack, because it doesn't filter by `signer_email`. That is the same tenant, and those notes are already shown in the attested rows, so nothing leaks. Either fix the wording ("notes already used in this pack") or filter by the current user's email if "own" is the product intent.
3. The sort compares `created_at` as strings. That is correct for uniform server ISO-8601 UTC, but would misorder mixed offsets or precision. Fine as long as the API format stays the same.
4. Add a test where the user edits a filled note into an invalid one and submits. This would show the field validation still blocks it (today it is only covered by code inspection).

## Verdict

**PASS**

## Re-check 1: PASS

Branch p/sme-council-tender-drafting/T-443-s3b (cd33dbb7), diff vs origin/main is test and wording only:
- Test now asserts `field.value === "Payroll export Nov 2026"` after the Use click, uses `await waitFor(() => expect(posts(m)).toBe(1))`, and checks the POST body note against the literal string (no longer circular). This addresses suggestion 1.
- The `reusableNotes` doc comment, the test header and the build note now say "any signer in the pack". This addresses suggestion 2.
- No logic change in `tender.tsx`.

Evidence: detached worktree at cd33dbb7, `npm ci` OK, `npx vitest run src/pages/tender.t443s3.test.tsx`: 1 file, 5/5 passed. (Full suite, tsc and build were run by the coordinator on the same tree: 554/554, clean.) Suggestions 3 and 4 remain optional.
