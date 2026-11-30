# NEXT: T-262 part 1 (run 84ff handoff, 2026-11-30T18:55Z)

State: branch p/sme-council-tender-drafting/T-262. Builder commit 65d62f23 adds `_uncovered_clause` to claimcheck.py rule 6 (partial-cover clause blocks; claim-like colon labels block; _PREDICATE comment reworded). Backend suite was 2513 pass / 1 skip / 2 xfail / 0 fail at 65d62f23.
Reviewer: CHANGES (reviews/T-262-review.md, commit 96751275). The exploit from T-252 suggestion 4 is fixed, but:

1. C1 (do first): honest headings now block. `sentence_spans` splits only on .!? so a heading line with no punctuation ("Using data to improve performance\n\nOur staff ... [E-1].") merges into the next sentence and its words count as an uncovered clause. Fix: treat a newline / blank line / heading-label separator (" - ", ":") as a clause boundary and exempt heading-shaped prefixes. Add an "unchecked on non-seeded claims" count to eval/replay_checker (score_seeded_claims only counts unsupported/contradicted, so the new false flags were invisible: rule6 unchecked 36->66 in A, 39->77 in B). Target: no new unchecked on non-seeded E2/E4 sentences vs main (E4 F03 is one).
2. C2: evasions still pass: "and consumables included", "and offer weekend and night cover" (run resets at "and" so runs stay short), "Uniquely in the sector,". Fix: do not end a run at a conjunction; widen _COMMIT generically (included, free, offer, cover, provide, unique...). Do not tune on spent probe sets.
3. Then full backend suite on the exact tree, reviewer re-review, merge.
Parts 2-3 of T-262 (opinion-claim prompt amendment, sealed set with spend) stay open on the board.
