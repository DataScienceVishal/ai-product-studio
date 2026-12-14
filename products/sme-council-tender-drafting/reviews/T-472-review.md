# T-472 review: attest_note hardening (T-471 security L1, L2, I1)

- Branch `p/sme-council-tender-drafting/T-472`, head `931931bc`, diffed with `git diff main...p/sme-council-tender-drafting/T-472`
  (5 files: `routes/tender.py`, `tests/test_tender_t313b.py`, `pages/tender.tsx`, `pages/tender.test.tsx`, `T-472-build.md`).
- Reviewer: reviewer agent, 2026-12-14. Read-only on product code.

## Verdict: PASS

All three T-471 findings are fixed. The client and server give the same answers apart from one known, documented gap. The tests
cover the attack strings from the security review. No honest script likely in this product's market (UK councils, notes in English)
is now refused. The cases that are refused are listed below as suggestions, not blockers.

## Evidence

- **Vitest** `npx vitest run src/pages/tender.test.tsx`: 1 file, **165 passed**, 0 failed (4.0 s).
- **Backend:** the pytest conftest needs psycopg and Postgres, which this session does not have, so the T-472 pytest block was not
  run here. Instead I pulled the real `_IGNORABLE_MARKS` and `attest_note` out of `routes/tender.py` with `ast` and ran them with
  the real `app.textsafe`. Every refusal case in the new test block is **REFUSED** (CGJ, VS16, VS1, VS17, Mongolian FVS1, Khmer
  inherent vowel, the 488-mark stack, 4 acutes). Every honest case is **ACCEPTED**. I checked the code points in the test files.
  The "three marks in a row is the limit" case really is `e U+0323 U+0302 U+0301` in both the backend and frontend tests, so the
  boundary is tested on both sides. The builder reports a full Postgres run of 14046 passed, 0 failed (`T-472-build.md`).
- **L1 coverage:** the Mn code points that are Default_Ignorable_Code_Point are U+034F, U+17B4-17B5, U+180B-180D, U+180F,
  U+FE00-FE0F and U+E0100-E01EF. `_IGNORABLE_MARKS` lists exactly these. The other ignorables are Cf (already refused) or Lo
  fillers (already in `_FILLERS`). The list is complete.
- **Client/server agreement:** I ran a 19-string corpus through both the server `attest_note` and the client `attestNoteProblem`
  (taken from `tender.tsx` and run in node). The corpus covers Hebrew, Myanmar, emoji+VS16, mark-count boundaries, the 501
  limit, fillers, NEL, NFD Vietnamese, Tibetan, U+20DD stacks and short Thai. They agree on 18 of 19. The one difference is
  `U+3164 x12 + "abc"`: the server refuses it and the client accepts it. That is the Hangul-filler gap `T-472-build.md` already
  names, and the server is still authoritative. The client now counts length in code points (`[...note].length`), which matches
  `len()` on the server and Postgres `String(500)`. It also now mirrors the one-mark-per-base rule and the Co/Cn/Cs refusal, so it
  agrees more closely than main does.
- **I1:** `log.error` now adds `constraint` (a schema identifier from `e.orig.diag`, not row data). The nested `getattr` handles a
  missing `diag`. This is safe.

## Cap of 3 marks in a row: is it reasonable? Yes.

Probe results with the real function:

| Input | Longest run of Mn/Me | Result |
|---|---|---|
| Modern pointed Hebrew (shin + dagesh + shin dot + qamats) | 3 | accepted |
| Arabic shadda + fatha + superscript alef | 3 | accepted |
| Vietnamese, NFD (macOS paste) | 2 | accepted |
| Devanagari with nukta, NFD | 1 | accepted |
| Yoruba, NFD (dot below + tone) | 2 | accepted |
| Tibetan subjoined stack | 3 | accepted |
| Thai, Khmer with real vowels | 1 | accepted |
| Biblical Hebrew with meteg | 4 | refused |
| Myanmar cluster with ha-htoe + u + anusvara + dot below (e.g. the "incite" word) | 4 | refused |

The only honest text refused is liturgical Hebrew and some Myanmar clusters. Neither is likely in a UK tender source note, and
3 is the cap the security review asked for. Accepted as is.

## Critical issues

None.

## Suggestions (non-blocking)

1. **Emoji with VS16 are now refused, with a message that doesn't say why** (`routes/tender.py:687`, `tender.tsx:1292`).
   `"Payroll export Nov 2026 ✅️"` (U+2705 U+FE0F) and a Japanese name with an IVS (U+E0100) were accepted on main and are refused
   now. Emoji pasted from Teams or iOS usually include U+FE0F. The user sees only "Say where the fact comes from, in 12 to 500
   characters...". The security review allowed either "refused or never counted". Refusing is the strict choice and is
   acceptable, but you could either (a) not count U+FE00-FE0F / U+E0100-E01EF as the visible mark instead of refusing them, or
   (b) add "no emoji or hidden characters" to `ATTEST_NOTE_HELP` so the refusal makes sense. Either way, add the emoji case as a
   test so the choice is pinned down.
2. **Duplicated literal list.** The ignorable range is written twice: the Python regex and the TS regex. Put a short comment in
   each that names the other (and the Unicode property it comes from), so a later edit changes both.
3. **Invisible literals in tests.** The new backend tests embed raw U+034F, U+FE0F, U+0301 and so on, which show as nothing in
   an editor or diff. Write them as `͏` escapes, as the older T-313b tests above them do, so a reviewer can see them.
   The frontend tests have the same problem.
4. The Hangul-filler client gap (known) could be closed by adding `/[ᅟᅠㅤﾠ⠀]/` to the client mirror.
   It is a one-line change.
5. Docstring of `attest_note` still says "Combining marks (Mn, Me: accents, vowel signs, variation selectors) are allowed".
   Variation selectors are now refused and runs are capped. Update the docstring.
