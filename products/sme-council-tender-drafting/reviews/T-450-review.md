# Review: T-450 (F-9 frontend leftovers)

Branch `p/sme-council-tender-drafting/T-450` at 2b08d409, compared with origin/main. Files changed: `app/frontend/src/pages/tender.tsx`, `app/frontend/src/pages/tender.f9.test.tsx`, `T-450-build.md`. There is no backend change.

**Verdict: CHANGES.** There is one blocking finding. It needs a one-line fix and a test.

## Evidence (app/frontend, clean worktree, node_modules symlinked)
- `npm test`: 13 files, **438 passed**, 0 failed.
- `npx tsc --noEmit`: clean.
- `npm run build`: OK (index JS 331.84 kB, gzip 100.01 kB).

## Probe: one-click guard (the F-9 table plus new cases)
I used a throwaway vitest file, now deleted. It ran `locateSentence` with the card's own three guards (duplicate span, overlap on every occurrence, doubt), then `removeSentence`.

| Text | Span | Result |
|---|---|---|
| `See Appendix A. We hold ISO 9001 [E-1]. ...` | `We hold ISO 9001 [E-1]` | removes `We hold ISO 9001 [E-1].` (correct) |
| `We serve Plan B. Our 40 staff [E-2] help. End.` | `Our 40 staff [E-2] help` | removes that sentence (correct) |
| `... within 30 min. We have 40 staff [E-3]. ...` | `We have 40 staff [E-3]` | correct |
| `We answered no. We have 40 staff [E-3].` | same | correct |
| `We met Option C. Then 40 staff [E-2] joined.` | same | correct |
| `We hold grade A. Staff 40 [E-1]. End.` | same | correct |
| `We cover Region B. Our 40 staff [E-2] help. End.` | `We cover Region B` | **withheld (doubt)**, good |
| `We have 40 staff [E-1] in Region B. Our vans are new.` | `We have 40 staff [E-1]` | **withheld (doubt)**, good |
| `We won Lot C. Our 40 staff [E-2] help. End.` | `Our 40 staff [E-2] help` | correct |
| `Sector E.`, `Zone 3 B.`, `REGION B.`, `Building B.\n`, `(Region B).`, `"Region B".`, `Région É.` before the span | sentence after the stop | correct sentence removed |
| `Our staff hold ISO 9001. Our staff hold ISO 9001 and we have 40 vans.` (other claim spans the repeated text) | `we have 40 vans` | **withheld (overlap)**, so finding (a) of the F-9 re-check is fixed |
| `Alpha 10 vans. We have 40 staff and Alpha 10 vans. End.` | `We have 40 staff` | **withheld (overlap)** |
| **`Contact John J. Smith who has 20 years. We have 40 staff.`** | **`Smith who has 20 years.`** | **one-click allowed, leaves `Contact John J. We have 40 staff.`** |
| **`Founded in 2010 by J. Smith, we have 40 staff [E-1]. End.`** | **`Smith, we have 40 staff [E-1].`** | **one-click allowed, leaves `Founded in 2010 by J. End.`** |

## Blocking

**B1. When a claim span starts right after an initial, the backward walk never classifies that stop, so one-click cuts the sentence in half.** `tender.tsx` ~L906, in `locateSentence`:

```ts
const k = abbreviationStop(before, stopRunEnd(before, m.index));
```

- `before` is `text.slice(0, a)`. `abbreviationStop` needs to see the next word (`text.slice(i + 1, i + 4)` must match `^\s+\p{Lu}`). That word lies after `a`, so it is cut off.
- As a result, the stop just before the span always comes back `"no"`, a sure sentence end. This applies to "John J.", "by J." and "Smith, J." alike. The new doubt rule and the old initial rule are both skipped in exactly this case.
- This case is realistic. The backend's `sentence_spans` (claimcheck.py L2944) cuts at every `. ` except titles and etc. Rule-6 and fail-closed `unchecked` claims therefore carry spans like `Smith who has 20 years.`.
- One click then saves a tender answer that ends `Contact John J.`. The build note says "John J. Smith now loses one-click", but that is only true when the span starts mid-sentence. The tests use `"40 staff"`, which hides the gap.
- **Fix:** classify against the full text. Indexes into `before` and `text` are the same below `a`, so the change is `abbreviationStop(text, stopRunEnd(before, m.index))`. After the fix, the `Region B. Our 40 staff help.` whole-sentence case becomes doubt and loses one-click. That is the rule the note describes.
- **Tests to add:** `locateSentence` with whole-sentence spans `Smith who has 20 years.`, `Smith, we have 40 staff [E-1].` and `Brown has 40 staff.`. Each should return `doubt: true`, or start at the true sentence start in the `by J.` case.

## Non-blocking

1. **Attested claims are matched by span, but `attestable[].seq` exists.** At ~L1051, `attestedSpans` is a `Set` of spans for the requirement.
   - If two claims in one draft share a span (one attested, one not, or the twin is `contradicted`/`unchecked`), both move to "Attested at sign-off". The unattested one then looks clean, and the card's "To review" stops matching the pack page count, which is per-requirement `attestedCounts`.
   - This is rare because of the backend `repeats` dedupe, and the export gate still blocks the claim, but the fix is simple. Match on `a.seq === c.seq && a.requirement_id === id`, and only when `serverFresh`: carried claims belong to an older version, whose attestations are void anyway.
2. **Attested counts disagree in two places on the draft page.**
   - The Alert at ~L1211 (`unresolved`) still counts attested claims and tells the user to edit or remove them.
   - `AnswerText` still marks attested spans `bg-red-200`, the same as live flags.
   - Pass the attested seqs to both so all four views agree: the card, the alert, the highlights, and the next link plus pack page (those last two are already consistent with each other).
3. **The attested list is hidden when nothing else needs review** (the card condition at L1107). This is the limit the build note admits. A one-line "N sentences attested at sign-off" outside the card would close it.
4. **Carried underline accessibility.**
   - The only explanation is `title="from the last check"`. Touch, keyboard and most screen-reader users don't get it.
   - Add a visible key line under the text ("Dotted underline: flagged at the last check, not re-checked yet") or `sr-only` text inside each carried `<mark>`.
   - Carried `unchecked`/`opinion` items now render red instead of amber, so the tone is lost. Keep the tone colour and add the dotted underline.
   - It is not confusable in practice. Carried items are passed only when `!serverFresh`, the dotted underline is a non-colour cue, and `bg-red-100` with slate text has ample contrast.
5. **Doubt reset (L911).** A sure start clears earlier doubt, which is correct. The forward doubt from a `maybe` that is skipped before a later sure stop is also kept, which is conservative and fine. No action needed.
6. Cancel-to-Rewrite focus, coverage reload after a check, and the fresh-check clearing of carried items are all done and tested. E2E (`tender_limits.cjs` / `e2e.sh`) still needs one CI run before merge, as noted in the F-9 re-check (e).

## Security and performance
- There is no new endpoint and no new data source. `attestable` comes from the existing tenant-scoped coverage route.
- The new code adds no `dangerouslySetInnerHTML`. Spans render as text inside `<bdi>`/`<mark>`.
- The overlap guard is O(claims × occurrences) on short answers, which is negligible.

## Re-check 1 (branch at 2506b5c7)

**Verdict: PASS.** B1 is fixed and tested, and non-blocking 1 and 2 are done. Non-blocking 3 is deferred, as the build note says, and is fine to track.

Evidence on the final tree (app/frontend, fresh worktree):
- `npm test`: **13 files, 442 passed**, 0 failed (4 new).
- `npx tsc --noEmit`: clean.
- `npm run build`: OK (index JS 332.18 kB, gzip 100.11 kB).

**B1 fixed.** `locateSentence` now classifies each backward stop against the full text (L907). I re-ran the probe through the card's three guards plus `removeSentence`:

| Text | Span | Result |
|---|---|---|
| `Contact John J. Smith who has 20 years. ...` | `Smith who has 20 years.` | withheld (doubt) |
| `Contact Smith, J. Brown has 40 staff. End.` | `Brown has 40 staff.` | withheld (doubt) |
| `Our lead is Mr J. Smith. ...` | `Smith.` | withheld (doubt) |
| `Founded in 2010 by J. Smith, we have 40 staff [E-1]. End.` | `Smith, we have 40 staff [E-1].` | one-click removes the whole sentence (`by J.` is an initial), leaves `End.` |
| `Ask for A. Smith. We have 40 staff.` | `Smith.` | removes `Ask for A. Smith.` (whole sentence) |
| `We cover Region B. Our 40 staff [E-2] help. End.` | either sentence | withheld (doubt), as the rule intends |
| `We won Lot C.` / `We serve Plan B.` / `See Appendix A.` + next sentence | either sentence, whole-sentence spans | correct sentence only |
| F-9 table rows 1 to 6, plus `by J. Smith, we grow`, `Acme Ltd. is`, `approx. 2m`, `No. 5 depot` | as before | unchanged and correct |
| Repeated other-claim spans (`Our staff hold ISO 9001` twice; `Alpha 10 vans` twice) | | withheld (overlap) |
| Duplicate span | | withheld (dup) |

No probe now deletes text outside the claim's true sentence or leaves a fragment.

**Non-blocking 1 done.** Attested claims are matched on `attestable[].seq === claim.seq` for this requirement, and only when the server result is fresh for this version. Test 6b covers two claims with the same span where only seq 2 is attested: one review item, and one attested item.

**Non-blocking 2 done.**
- The "not supported" alert excludes attested claims ("1 claim is not supported", tested).
- `AnswerText` gets `liveMarks` without attested claims (tested).
- Card, alert, highlights, next link and pack page now agree.

**Non-blocking 4 done.** There is a visible legend line (`carried-legend`, tested). Carried `unchecked` items stay amber with a dotted underline.

**Remaining, non-blocking:**
- (a) Item 3: the attested list is shown only inside the card. Track it.
- (b) The comment before `attestedNow` (around L1040) lost its indentation in the edit. Cosmetic.
- (c) E2E (`e2e.sh` / `tender_limits.cjs`) still needs one CI run at merge.
