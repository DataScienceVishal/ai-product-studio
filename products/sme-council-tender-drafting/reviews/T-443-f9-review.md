# Review: p/sme-council-tender-drafting/T-443-f9 (F-9 flag-first review)

Reviewer run, 2026-12-13. Diff `origin/main...d693d53b`: `app/frontend/src/pages/tender.tsx` (+226/-16), new `tender.f9.test.tsx` (36 tests), build note `T-443-f9-build.md`.

**Verdict: CHANGES** (2 blocking findings, both frontend-only and small).

## Summary

The feature puts flagged sentences first on the draft page, with one-click Remove and Rewrite, a next-answer link, and a pack-page shortcut. The server stays authoritative: there is no backend, gate or claim-check change. Fixes save through the existing `PUT /api/requirements/{id}/draft` with `base_version = d.version`, and the backend rejects a stale base with 409 `stale_version` (routes/tender.py:615) and a locked pack with 409 `pack_locked` (:607). A new version has no claims and `checked=false` (routes/tender.py:674-680), so the server's export gate never sees a "fixed" answer as clean. The helpers are pure and readable, and the paragraph-preserving join works for every case I tried (middle, start, end, whole paragraph, bullets, CJK, RTL).

There are two problems. The sentence finder sometimes takes in the neighbouring sentence, so a one-click Remove can delete a supported sentence and its `[E-n]` citations. And the carried-claims state is never cleared on Edit or Redraft, so verdicts from an old check can show against new text as if they were current.

## Evidence (run in app/frontend)

- `npm test` (vitest run): **13 files, 415 tests passed, 0 failed** (379 before plus 36 new). I did not see the flaky App.test case this run.
- `npx tsc --noEmit`: clean (exit 0).
- `npm run build`: OK (index JS 328.57 kB, gzip 98.84 kB).
- Probe of `sentenceAround`/`removeSentence` (a temporary test file, deleted afterwards). The results:

| Text | Span | Sentence the card shows and Remove deletes |
|---|---|---|
| `See Appendix A. We hold ISO 9001 [E-1]. Staff are vetted [E-2].` | `ISO 9001` | `See Appendix A. We hold ISO 9001 [E-1].` (two sentences) |
| `We serve Plan B. Our 40 staff [E-2] help. End.` | `40 staff` | `We serve Plan B. Our 40 staff [E-2] help.` |
| `We respond within 30 min. We have 40 staff [E-3]. Founded 2010 [E-1].` | `within 30 min` | `We respond within 30 min. We have 40 staff [E-3].` (takes a cited sentence) |
| `We answered no. We have 40 staff [E-3].` | `answered no` | whole text (refused only because the result is empty) |
| `Our turnover is £2m [E-1]. ... Our turnover is £2m in 2019.` | `Our turnover is £2m` | always the first occurrence, whichever sentence the claim belongs to |

## Blocking findings

**B1. One-click Remove can delete a neighbouring sentence and its citations.** `tender.tsx` `isAbbreviationStop` (about lines 829-835) and `sentenceAround` (about 851-880).
- Why it matters: this was the review's main question, and the answer is yes. A single capital letter before a full stop is treated as a name initial whenever a capital follows. So "Appendix A.", "Plan B.", "Lot C." and "Schedule D." do not end the sentence. Sentence-final "no.", "min.", "max.", "st.", "est." and "co." are skipped the same way. The flagged sentence then merges with the next or previous sentence, which may be a supported, cited claim, and Remove deletes both. Tender answers often say "Appendix A." and "within 30 min.". When the span occurs twice, the first occurrence is used (`text.indexOf`), so Remove can also delete a sentence that is not the one the claim was about. The card does show the full sentence, but a flag-first flow exists so that users skim, and the deleted citations are silent data loss. Recovering it means re-editing from the version history.
- Fix, both parts:
  1. Before offering one-click Remove or Rewrite, refuse (show the existing "use Edit" message) when:
     - the span occurs more than once in `d.text`, or
     - the computed sentence range overlaps the first-occurrence range of any *other* claim from the last check, supported ones included.

     This is a simple, general guard against taking another claim's text and citations.
  2. Narrow the heuristics:
     - treat a capital initial as an initial only when the next word is also capitalised *and* the letter is not preceded by a word such as Appendix, Annex, Schedule, Lot, Plan, Part, Section or Option. Simpler: only when the letter itself follows a space and the previous token is not a word of two or more letters.
     - for the lower-case list entries (`no`, `min`, `max`, `st`, `est`, `co`, `ref`, `fig`), only suppress the stop when the next character is lower case or a digit.

  Add regression tests for the rows in the probe table above.

**B2. Carried claims outlive the text they describe, so old verdicts show as current.** `tender.tsx`: `save` (about 962-965), `redraft` (971), the carried state (946, 978, 980) and `reviewItems` (982-985).
- Why it matters: `carried` is cleared only when a fresh *checked* server result arrives (`checkedNow`). Suppose the user fixes one sentence and then uses Edit or Redraft. The new version is unchecked, so `serverFresh` is false and the card keeps listing the old check's verdicts, reasons and evidence quotes against the new text, with "To review: N sentences". If an AI redraft reuses a phrase (common with names and accreditations), that phrase is underlined and offered for Remove as if it were the current verdict. If it does not, the item stays listed with "could not be found". That contradicts the build note ("dropped if the text no longer contains them").
- Fix:
  - call `setCarried(null); setFixed(false)` (or keep a "unchecked edit" note) in `save` and `redraft`;
  - in `reviewItems`, drop carried items whose span is not in `d.text`, keeping the not-found message only for server-fresh claims;
  - add tests: (a) after a fix, a fresh checked result clears the carried items, (b) Edit or Redraft after a fix clears them, (c) a second fix uses the new `base_version` and carries the remaining items.

## Non-blocking findings

1. **Stale window after a successful fix** (`fix`, about 988-998). `act` sets `working=false` before `data`/`claims` reload, so for one round trip the old version and the old server claims render again. The just-fixed item reappears with enabled buttons, and a click returns a confusing 409. Safe because of `base_version`, but await the reloads (or keep the buttons disabled until `d.version` changes) before re-enabling.
2. **409 handling.** On `stale_version` the user sees "Reload and edit the latest version" but nothing reloads. Call `data.reload(); claims.reload()` on a 409 so the card rebuilds on the latest text.
3. **Clean-looking heading.** When every item is fixed, the heading reads "No flagged sentences left to review" while the version is unchecked. A rewrite may itself be unsupported, and a rewrite that leaves the sentence unchanged still removes it from the list. Say instead "No flagged sentences left. This version has not been checked yet: press Check the claims." The Claims card's unchecked alert helps, but the heading is what gets read.
4. **Locked pack.** The card itself is still shown on a signed or exported pack (only the buttons are hidden); the build note says it is hidden. `locked` is also false until `usePackStatus` loads, so the buttons flash on a signed pack. The server refuses with `pack_locked`, so this is safe, but gate the card on `status` being loaded and `!locked`.
5. **Next link goes stale after a check.** The `usePackStatus` callback reloads `data` and `claims` but not `cov`, so after Check the claims "Next answer to review (N left)" or "No other answers have flagged sentences." reflects the earlier coverage. Add `cov.reload()` to that callback.
6. **Attested claims are counted as flagged.** `blockingCount` counts attested `unsupported` claims (T-312), so the pack-page "Review flagged sentences (N)" and the next-link never reach zero for a pack the owner has legitimately attested. A fix through the card also silently cancels the attestation. Consider subtracting attested claims, or at least labelling them "attested" in the card.
7. **Highlighting.** Carried items are not underlined in `AnswerText`, because it uses only the server claims. The card is the only place they show, which is acceptable but inconsistent.
8. **Accessibility.**
   - Good: label-in-name aria-labels, a labelled textarea, `role="status"` and `role="alert"`, `dir="auto"` and `<bdi>`, focus moved to a `tabIndex=-1` region, wrapping at phone width.
   - Gaps: the focused region has no accessible name (`aria-labelledby="review-title"` on the div would help), and the Rewrite form's Cancel does not return focus to the Rewrite button.
9. **The time-saving estimate is reasoned, not measured.** That is fine as a note, but it should not be quoted as evidence toward the 10-minute bar.
10. **E2E not run.** Run `app/scripts/e2e.sh` (or CI) once before merging. Supported rows now sit inside a closed `<details>`, and Playwright visibility checks on `tr[data-verdict=supported]` would fail if any exist.

## Security

There is no new endpoint and no authorization change. User text is rendered as React text (no `dangerouslySetInnerHTML`), so there is no XSS. Coverage is loaded with the same tenant-scoped API. Nothing new is sent to the AI. No secrets are touched.

## Re-check 1 (branch at 6942ef90)

**Verdict: PASS.** Both blocking findings are fixed and covered by tests. No backend, gate or claim-check file changed.

Evidence on the final tree (app/frontend):
- `npm test`: **13 files, 425 tests passed, 0 failed** (415 before plus 10 new).
- `npx tsc --noEmit`: clean.
- `npm run build`: OK (index JS 330.05 kB, gzip 99.39 kB).

**B1 fixed.** I re-ran the probe with the original rows plus new edge cases:

| Text | Sentence the card now shows and removes |
|---|---|
| `See Appendix A. We hold ISO 9001 [E-1]. ...` | `We hold ISO 9001 [E-1].` |
| `We serve Plan B. Our 40 staff [E-2] help. End.` | `Our 40 staff [E-2] help.` |
| `We respond within 30 min. We have 40 staff [E-3]. ...` | `We respond within 30 min.` |
| `We answered no. We have 40 staff [E-3].` | `We answered no.` |
| `We met Option C. Then 40 staff [E-2] joined.` | `Then 40 staff [E-2] joined.` |
| `We hold grade A. Staff 40 [E-1]. End.` | `We hold grade A.` |

Cases that must not split still hold together: `Founded in 2010 by J. Smith, ...`, `Acme Ltd. is based in Leeds`, `approx. £2m`, `No. 5 depot`, `ref. 12 applies`. Paragraph removal is unchanged.

There is also a new safety guard: one-click Remove or Rewrite is withheld, with a plain reason and Edit offered instead, when:
- the span occurs more than once in the text, or
- the chosen sentence overlaps another claim's span, supported claims included.

This catches any merge the heuristics still miss whenever the neighbouring sentence carries a claim.

**B2 fixed.**
- Edit-save and Redraft clear the carried claims.
- Carried claims are filtered at render to those whose text is still in the answer.
- A fresh checked result still clears them through the `checkedNow` effect.
- Tests cover a second fix (new `base_version`), Edit clearing, Redraft clearing and dropping missing text.

**Non-blocking items taken (verified in the diff):**
- (1) An `awaiting` state keeps the one-click buttons disabled until the fixed version loads.
- (2) A 409 reloads the draft, claims and coverage.
- (3) The heading for "nothing left" now says the version is not checked yet.
- (4) The card is hidden until pack status loads, and on signed or exported packs.
- (5) The coverage link refreshes after a check.
- (8, part) The focus region is named by `aria-labelledby`.

**Remaining non-blocking items (fine to merge; track them):**
- (a) The overlap guard uses the first occurrence of the other claims' spans. If another claim's span also appears inside this sentence while its first occurrence is elsewhere, the guard does not fire. This is rare, and the other claim's text survives elsewhere.
- (b) A label word not in `LABEL_WORDS` (for example "Region B. Our ...") can still merge two sentences. The overlap guard covers this when the neighbour holds a claim. With rule-6 unchecked detection, fact-bearing sentences nearly always do.
- (c) Original items 6 (attested claims counted as flagged, and a fix cancels the attestation), 7 (carried items not underlined) and Cancel focus return are deferred.
- (d) There is no explicit test for "a fresh check clears the carried items" or for the next-link refresh after a check.
- (e) E2E (`app/scripts/e2e.sh`) still needs one run in CI before or at merge, because supported rows now sit inside a closed `<details>`.
