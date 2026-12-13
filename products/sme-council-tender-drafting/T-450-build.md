# T-450 build note: T-443 F-9 leftovers (frontend only)

Branch `p/sme-council-tender-drafting/T-450`. Files: `app/frontend/src/pages/tender.tsx`, `app/frontend/src/pages/tender.f9.test.tsx`. No backend change.

## Changes
1. **Overlap guard**: the check against other claims' spans now walks every occurrence, not just the first. One-click is withheld if any occurrence overlaps the chosen sentence. Test added.
2. **Label stops, rule instead of a longer list**: a single capital letter plus a full stop before a capitalised word is classified (`abbreviationStop`):
   - after a lower-case word or at text start: an initial, not a stop ("by J. Smith");
   - after a word in `LABEL_WORDS`: ends the sentence (unchanged);
   - after any other capitalised word or a number ("Region B.", "Zone 3 B.", "Sector E.", "John J. Smith", "Smith, J."): **unknown**. Nothing is split, and `locateSentence` returns `doubt: true` when such a stop lies between the span and its sentence edge (a later sure start/newline clears earlier doubt). The card then withholds Remove/Rewrite and says why, offering Edit. `sentenceAround` keeps its old signature. The reviewer's probe table, "J. Smith", "No. 5", "Ltd.", "approx." all still hold (tests).
3. Test: a fresh checked result clears the carried items (the fixed-note goes, the card shows the server's claims).
4. Cancel in Rewrite returns focus to that sentence's Rewrite button (`id=rewrite-btn-<seq>`). Test.
5. Test: after a check the coverage is reloaded and the next-answer link changes.
6. **Attested claims**: coverage already carries `attestable[].attestation_id`, so no backend change was needed. An attested flagged claim is not counted in "To review", gets no buttons and shows "Attested at sign-off". The next link and the pack page's "Review flagged sentences (N)" subtract attested claims (`attestedCounts`, optional arg on `blockingCount`, `flaggedRows`, `nextToReview`). Matching is by requirement id and exact span. Tests added. Limit: the attested sentence only appears inside the review card, which shows when something else needs review or after a fix.
7. **Carried items underlined** in the draft text with `title="from the last check"`, `data-carried`, a paler dotted-underline style. Done (low risk: they only show while the server result is not fresh for this version). Test added.

## Review round 1 fixes (review e269d168)
- B1: `locateSentence` backward walk now classifies stops against the full text, so a span starting right after an initial or label ("Smith who has 20 years." after "John J.") is doubtful and gets no one-click. Tests for both reviewer examples, a label case, an initial after a lower-case word, and sure ends.
- Attested claims matched by claim seq (not span), only when the server result is fresh for this version.
- The "not supported" alert and the red highlights exclude attested claims.
- Carried underline has a visible legend line ("Dotted underline: flagged at the last check, not re-checked yet."); unchecked carried items stay amber.
- Not done: review non-blocking 3 (attested list shown outside the card).
- Counts now: 13 files, 442 tests passed; tsc clean; build OK.

## Skips
- E2E (`tender_limits.cjs`) not run: needs Postgres/CI.

## Counts (app/frontend, final tree)
- `npm test`: 13 files, 438 tests passed (428 before, 10 new).
- `npx tsc --noEmit`: clean.
- `npm run build`: OK (index JS 331.84 kB, gzip 100.01 kB).

## Reviewer notes
- The "maybe" rule is deliberately cautious: "John J. Smith" now loses one-click for sentences next to that stop. It never merges silently.
- Attestation matching by exact span could miss if the span text differs between claims and attestable (not expected; both come from the same claim row).
