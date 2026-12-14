# Review: p/sme-council-tender-drafting/T-489 (head 08b1932a)

Reviewer: reviewer agent, 2026-12-14. Scope: `git diff main...08b1932a` (5 files: tender.tsx, tender.t489.test.tsx, word_count_cases.json, test_tender_word_count_parity.py, T-489-build.md). Context: T-488-bughunt.md B-488-1, B-488-2.

**Verdict: CHANGES** (one small fix; B-488-1 is fully correct)

## Summary
- B-488-1 (word count parity): correct. `PY_SPACE` matches Python `str.split()` whitespace exactly (exhaustive check below). Shared fixture is used by both vitest and pytest, so the two sides cannot drift silently.
- B-488-2 (Save after sign-off elsewhere): the Save path works as specified. But the new branch sits in the shared `act()` helper, which the one-click Fix / Rewrite path also uses. On that path it shows the wrong text as "Your unsaved text" (see C-1).

## Evidence
- Whitespace set, exhaustive: Python `[c for c in map(chr, range(0x110000)) if c.isspace()]` gives 29 code points: 9,a,b,c,d,1c,1d,1e,1f,20,85,a0,1680,2000-200a,2028,2029,202f,205f,3000. A node script that loads the `PY_SPACE` literal from tender.tsx and tests every code point from 0 to 0x10FFFF (surrogates skipped) gives the same 29, in the same order. U+FEFF, U+180E, U+200B and U+2060 are not in either set.
- Frontend: `npx vitest run`: 17 files, 535 tests passed. `npx tsc -b`: exit 0. `npm run build`: built OK (index js 337.23 kB).
- Backend: `pytest tests/test_tender_word_count_parity.py` against local Postgres 16: 25/25 passed (Postgres was started for the run and stopped after). Also checked directly: all 25 fixture cases give `gate.count_words == draft.count_words == count`.
- 409 handling: the `pack_locked` branch closes the editor, sets the message, keeps the text in a read-only textarea that selects its text on focus, and calls `refresh()` plus `data/claims/cov.reload()`. `locked` comes from `status`, so after refresh Edit, Redraft and Check go (`!editing && !locked`, tender.tsx:1285). Other 409s still go through the old `else if` branch, which reloads.

## Critical issues

### C-1 The `pack_locked` branch in shared `act()` shows wrong or empty "unsaved text" for one-click fixes
- Where: `app/frontend/src/pages/tender.tsx:1105-1107` (`setLostText(text)` inside `act`). The same `act` is used by `fix()` at tender.tsx:1164, which PUTs `newText` (a sentence fix or Rewrite) to the same endpoint and can get the same 409 `pack_locked` in the same two-tab race. `fix` never sets `text`.
- Why it matters: if the pack is signed off in another tab while the user applies a fix or a Rewrite, the page says "your edit was not saved. Your text is kept below so you can copy it". The box then shows `text`, which is either `""` (Edit was never opened) or text left over from an earlier edit session, not what they just wrote. After the refresh the review card (gated on `!locked`, tender.tsx:1199) goes away, so their Rewrite text is lost too. The message promises the text is kept, but it isn't the right text. That is worse than the old behaviour, which only reloaded.
- Fix: capture the text at the call site instead of reading editor state in `act`. For example, give `act` an optional `unsaved?: string` (`save` passes `text`, `fix` passes `newText`), and set `lostText` only when it is given. Or handle `pack_locked` inside `save`/`fix`. Add a vitest case: a Fix or Rewrite gets 409 `pack_locked`, and the box shows `newText`, or no box appears if you decide fixes need none.

## Suggestions
- S-1 `lostText` is never cleared. If the pack is reopened while the page is open (the status poll makes `locked` false), pressing Edit and then saving brings back the stale "signed off elsewhere" box. Clear it in the Edit button handler and on a successful save.
- S-2 The test file header says "on every Python str.split() whitespace character", but the fixture leaves out 12 of the 29 (\t, \n, \r, U+2001-U+2009). Generate one case per code point (cheap, and it makes the claim literally true), or soften the comment. Parity is already proven by the exhaustive check above, so this is about keeping the claim honest.
- S-3 In `act`, `setProblem(errorText(err))` runs and is then overwritten in the `pack_locked` branch. Harmless, but a single `if/else` that sets the message once reads more clearly. The `} else` followed by `if` on the next line is also an odd layout. Put them on one line as `} else if`.
- S-4 The banner says "signed off elsewhere" twice (problem line plus the lost-edit paragraph). Keeping one is enough.
- S-5 As T-489-build.md notes, add the two-tab sign-off-then-Save case to the Playwright E2E plan.

## Security / performance
No new endpoints, no new data flows, no new dependencies. The readonly textarea renders user text through React (escaped). The refresh on 409 is one batch of four GETs per failed save, so no cost or loop concern.

## Re-check 1 (head 4f9f9f38)

**Verdict: PASS**

- C-1 fixed. `act(fn, unsaved?)`: `save` passes `text` and `fix` passes `newText`. `lostText` is set only when `unsaved` is given, so a `pack_locked` from any other caller cannot show stale editor text. The new vitest case ("a one-click fix that hits pack_locked shows the fix text, not the editor text") clicks "Remove this sentence" against a 409 `pack_locked` and expects the box to show "We deliver on time.". It is a real regression test: put back the 4ad2ff80 `tender.tsx` and it fails (1 failed, 40 passed in tender.t489.test.tsx). With the fix it passes.
- S-1: `lostText` is cleared on Edit, after a successful save and after a successful fix. S-3: the message is now set once and the `conflict` reload covers both 409s, so other 409s still reload as before. S-4: the paragraph no longer repeats "signed off elsewhere".
- S-2: the fixture now has 38 cases, and every one of the 29 Python `isspace()` code points appears in at least one (checked by script; none missing). All 38 give `gate.count_words == draft.count_words == count`. `PY_SPACE` unchanged: the exhaustive scan still gives the same 29 code points.
- Frontend: vitest 17 files, 549 passed. `tsc -b` exit 0. `npm run build` OK.
- Backend: `pytest tests/test_tender_word_count_parity.py` against local Postgres 16: 38 passed.
- Still open (not blocking): add the two-tab sign-off case to the Playwright E2E plan (S-5).
