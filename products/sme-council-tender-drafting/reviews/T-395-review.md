# Review: p/sme-council-tender-drafting/T-395 (names_in / names_missing Unicode + possessive)

Reviewer: reviewer agent. Reviewed code head f7ae3a96 (branch head f1d5658e adds only a `state/BOARD.md` line).
Sources: reviews/T-382-namesin-review.md (S1, S2), reviews/T-382-namesin-security.md (P1-P5), T-395-build.md.

## Verdict: CHANGES

One fail-open regression: stripping format (Cf) characters in `_fold_names` glues a name onto the word before it, so a
name that main extracts and blocks is now dropped and the invented claim exports. Everything else in the change is sound.

## Summary

- S1/P5 (possessive on the evidence side): correct and safe. `have |= {w.removesuffix("'s") ...}` only ever adds the
  stem of a token the evidence spells as `X's`, which is a mention of X. No probe turned the stripped stem into a
  different name (`Brien's` holds `Brien` but not `O'Brien`; `Jones's` does not hold `Jone`; `Tesco's's` does not hold
  `Tesco`). Multi-word runs still need the whole run in `hay`, untouched.
- S2/P1 (Unicode names): the widened `_NAME_W` closes the main gap. Accented, Greek-start, Cyrillic-start, mixed-script,
  fullwidth, maths-alphanumeric, titlecase and decomposed (combining-mark) names are now extracted and block when invented.
- Homoglyphs: fail closed. A Cyrillic/Greek letter inside a Latin name yields a different token (`match_tokens` NFKD does
  not fold scripts), so it blocks unless the evidence has the same spelling. Test covers `O'Вrien` vs `O'Brien`.
- Performance: no catastrophic backtracking. Letter class and `\s` are disjoint, starts are anchored at `\b`. 100k-500k
  char pathological inputs run in 0.02-0.25 s (table below).
- Tests: `pytest tests/test_tender_claimcheck*.py -n 3 -q` on the branch: **10322 passed, 59 skipped, 30 xfailed in 380 s,
  0 failed** (matches the build note: main 10302 + 20 new).

## Critical issues

### C1. Cf stripping glues a name to the preceding word: invented name now exports (fail-open regression)

`app/backend/app/tender/claimcheck.py:414-417` (`_fold_names`), used at line 424 in `names_in`.

`"".join(c for c in s if category(c) != "Cf")` deletes ZWSP U+200B, word joiner U+2060, BOM U+FEFF etc. When one of
these separates a lower-case word or a digit from a name, the name loses its leading `\b` and neither `_CAPS_RUN` nor the
one-word pattern matches it. On main the format character is a non-word character, so `\b` holds and the name is caught.
NFKC can do the same by turning a non-word symbol into letters (`™` -> `TM`).

Probe (`names_missing(claim, "Our lead Tom Jones runs it with Tesco.")`):

| claim | main | branch |
|---|---|---|
| `We supply the​Asda stores.` | `['Asda']` (blocks) | `[]` (**exports**) |
| `We supply with⁠Asda.` | `['Asda']` | `[]` (**exports**) |
| `We supply 2​Asda stores.` | `['Asda']` | `[]` (**exports**) |
| `We supply x™Asda stores.` | `['Asda']` | `[]` (**exports**) |

Why it matters: this is the exact class of input (invisible Unicode in LLM output or a poisoned source doc) T-395 set out
to close, and the checker must fail closed. It also adds an honest false block: `Our lead Sarah​O'Brien runs it.`
against evidence `Sarah O'Brien` passed on main and now blocks as `['SarahO', 'Brien']` (the build note lists this).

Fix (either; the first is simplest and provably no worse than main):
1. In `names_in`, also scan the un-folded text (only `strip_marks` + FY rule, with Cf replaced by a space) with the new
   `_NAME_W` patterns and add any name not already in `out`. A name main would extract is then always checked.
2. Or make the fold context-aware: delete a Cf character only when the next character is a lower-case letter (intra-word:
   `As­da` -> `Asda`), otherwise replace it with a space (`the​Asda` -> `the Asda`,
   `Sarah​O'Brien` -> `Sarah O'Brien`). Apply the same function to the evidence. This still leaves the NFKC `™` case,
   so pair it with (1) or apply NFKC per-token.

Add the four rows above as tests that assert a non-empty result, plus the ZWSP-between-names honest pass.

## Suggestions / follow-ups (low, not blocking)

- L1 (pre-existing gap, also on main): `_UC` covers only U+00C0-U+052F. Upper-case letters outside it are not a name
  start: Latin Extended Additional (`Ạsda` "Ạsda", which NFKC produces from `Ạ`), Armenian `Ա`, Cherokee
  `Ꭺ` (a look-alike of A). All give `names_in == []`. Build `_UC` from every BMP code point with `isupper()` (or
  `istitle()`), it is still one character class.
- L2 (pre-existing): a combining mark that does not compose under NFKC splits the word (`A̵sda` -> nothing extracted).
  Consider dropping `Mn` characters in the claim-side fold (match_tokens already ignores them).
- L3 (pre-existing): a name glued to a digit or footnote mark (`Asda2`, `Asda¹`) is never extracted (no `\b` after the
  last letter). Fold superscripts away or relax the trailing `\b` to `(?![^\W\d_])`.
- L4 (pre-existing): U+2018 used as an apostrophe (`O‘Brien`) is not in `_APOS`, so the claim yields `Brien` and an
  honest `O'Brien` in the evidence false-blocks. `match_tokens` already folds U+2018; add it to `_APOS`.
- L5: `_CAPS_RUN` is also used at line 4033 on un-folded `masked` text. It now matches more (fail closed via
  `names_missing`), but U+02BC/Cf are not folded there; worth a test once C1 is fixed.
- P2-P4 leftovers in the build note (hyphen/pipe splits, `hay` substring, sentence-initial one-word names) remain open.

## Evidence

Other probes (branch result; main in brackets when different):

```
possessive Brien's vs O'Brien    missing=["O'Brien"]
possessive Brien's vs Brien      missing=[]              (main ['Brien'])
Jones's -> Jone                  missing=['Jone']
Tesco's's -> Tesco               missing=['Tesco']
soft hyphen As­da           missing=['Asda']        (main [] - fixed)
decomposed Zoë Nuñez missing=['Zoë Nuñez']   (main ['Zoe','Nun'])
Cyrillic e inside Tеsco          missing=['Tеsco']       (main [] - fixed)
Greek Alpha start Αsda           missing=['Αsda']        (main [])
Cyrillic-only Асда mid-sentence  missing=['Асда']        (main [])
fullwidth / math-bold Asda       missing=['Asda']        (main [])
titlecase Džukic                 missing=['Džukic']      (main [])
ligature Oﬃce Depot              missing=['Office Depot'](main ['Depot'])
U+1EA0 / Armenian / Cherokee     missing=[]              (same on main, L1)
A̵sda                       missing=[]              (same on main, L2)
Asda2 / Asda¹               missing=[]              (same on main, L3)
```

Timing (`names_missing` on branch):

```
'A'+'é'*1e5+'1'        100002 chars 0.016s
'Ab '*1e5              300001 chars 0.175s
"O'"*1e5+'Brien'       200005 chars 0.042s
'Ваня '*1e5            500000 chars 0.254s
ZWSP-joined 'Ab'*1e5   299999 chars 0.045s
'Zoë1 '*1e5            500000 chars 0.090s
evidence "Tesco's "*1e5 800000 chars 0.206s
```

## Re-check 1 (round 2)

Reviewer: reviewer agent. Reviewed branch head 43b82141 (code commit 2fe920ff, `names_in` now unions two readings with Cf
read as a space; U+2018 added to `_APOS`). Compared against main 0e4670ee and round-1 code f7ae3a96.

### Verdict: PASS

C1 is fixed. Every glued-name probe that exported on round 1 now blocks, the same as main. The union of readings can only
add names compared with the raw reading, so round 2 never checks fewer names than main does. I found no invented name that
main blocks and this branch exports. The honest ZWSP-between-names case passes again, and L4 is fixed. Runtime is linear.
The remaining items are low and fail closed, or they are gaps main already has. Carry them to a follow-up task.

### Probe table

`names_missing(claim, "Our lead Tom Jones runs it with Tesco.")` for invented names. Honest rows use the evidence shown.
Result columns are main / round 1 / round 2. `[]` on an invented row means it exports.

| kind | claim | main | r1 | r2 |
|---|---|---|---|---|
| inv | `the<ZWSP>Asda` | Asda | **[]** | Asda |
| inv | `with<WJ U+2060>Asda` | Asda | **[]** | Asda |
| inv | `2<ZWSP>Asda` | Asda | **[]** | Asda |
| inv | `x(TM U+2122)Asda` | Asda | **[]** | Asda |
| inv | `the<SHY>Asda`, `<LRM>`, `<RLM>`, `<RLO>Asda<PDF>`, `<BOM>`, `<ZWJ>`, `<U+180E>`, `<U+2061>`, `<tag U+E0041>`, `<ZWSP><ZWSP><SHY>` | Asda | **[]** | Asda (all) |
| inv | `Our lead<ZWSP>Asda` | Asda | **[]** | Asda |
| inv | `Tom<ZWSP>Smith` | Smith | TomSmith | Tom Smith |
| inv | `Sarah<ZWSP>O'Neill` | Sarah, O'Neill | SarahO, Neill | Sarah O'Neill |
| inv | `Mur<ZWSP>phy` / `Tes<SHY>cos` / `Jo<SHY>nes<ZWSP>worth` / `Tom Jo<ZWSP>hnson` | Mur / Tes / Jo / Tom Jo | full name | Mur / Tes / Jo / Tom Jo (blocks) |
| inv | `As<SHY>da`, `As<ZWSP>da` | **[]** | Asda | **[]** (same as main, see L6) |
| inv | `Tom<ZWSP>kins`, `Tom<SHY>kins` (Tom in evidence) | **[]** | Tomkins | **[]** (same as main, see L6) |
| inv | fullwidth `Ａsda`, Cyrillic `Аsda`, `Tеsco` (Cyrillic e), Greek `Αsda` | [] | blocks | blocks |
| inv | `Zoë Núñez`, `Łukasz`, `Émile` | [] | blocks | blocks |
| inv | `Murphy’s` / `Murphy‘s` team | Murphy | Murphy | Murphy |
| inv | `O’Neill` / `O‘Neill` | O’Neill / Neill | same | O’Neill / O‘Neill |
| inv | `<RLO>ztruM<PDF>` (visually "Murtz") | [] | [] | [] (out of scope: bidi-reversed text has no capital start) |
| hon | `Sarah<ZWSP>O'Brien` vs `Sarah O'Brien` | [] | **SarahO, Brien** | [] |
| hon | `Sarah<WJ>O’Brien` vs `Sarah O'Brien` | [] | **block** | [] |
| hon | `Run by O‘Brien‘s team.` vs `Run by O'Brien.` | Brien | Brien | [] (L4 fixed) |
| hon | `Run by O'Brien.` vs `O‘Brien‘s team` / `O’Brien’s team` | O'Brien | [] | [] |
| hon | `<LRM>Tesco<LRM>`, `OʼBrien`, `Ｔesco`, `Łukasz Nowak`, `Анна`, `Zoë Núñez` | [] | [] | [] |
| hon | `Tes<SHY>co` / `Tes<ZWSP>co` vs `Tesco` | Tes | [] | Tes (false block, same as main, fails closed) |
| hon | `Zoe+U+0308 Nu+U+0301n+U+0303ez` (decomposed) vs composed | Nu | [] | Nu (same as main, L2) |
| hon | `Tesco™` vs `Tesco` | [] | TescoTM | **TescoTM** (L7, new in round 1) |
| hon | `Trustpilot²` vs `Trustpilot` | [] | [] | **Trustpilot²** (L8, new in round 2) |
| hon | `Tesco™` vs `Tesco™`, `Microsoft Teams™` vs same, `Xero℠` vs same | block | block | block (pre-existing, L7) |

Each probe ran against the main, f7ae3a96 and 43b82141 backends in separate worktrees.

### Runtime

`names_missing` on the branch with the two readings (one NFKC + two regex passes per reading):

```
'Ab​'*1e5            300000 chars 0.196s
'​'*3e5              300000 chars 0.085s
'the​Asda '*5e4      450000 chars 0.161s
'x™Asda '*5e4        350000 chars 0.149s
'Ab '*1e5                 300000 chars 0.170s
'Ваня '*1e5               500000 chars 0.306s
"O'"*1e5+'Brien'          200005 chars 0.071s
'A'+'ﬁ'*1e5          100001 chars 0.056s
```

Linear, with no pathological case.

### Tests

Local Postgres 16, venv from `requirements-dev.txt` plus pytest-xdist.
- `pytest tests/test_tender_claimcheck_t395.py tests/test_tender_claimcheck_t382*.py`: **36 passed in 18.96 s**.
- `pytest tests/test_tender_claimcheck*.py -n 8` (75 files): exit 0, junit `tests=10417 failures=0 errors=0 skipped=89` (skipped counts the
  59 skips and 30 xfails), so **10328 passed, 0 failed** in 290 s. That is round 1's 10322 plus the 6 new round-2 tests.

### Must-fix

None.

### Lows for a follow-up task (all fail closed or already on main)

- L6 (on main; round 1 had closed it, round 2 reopens it): a format character inside a word splits it. An invented name
  whose first part is a stop word or is in the evidence then exports: `As<SHY>da` gives `As` (stop word), and
  `Tom<ZWSP>kins` gives `Tom` (in evidence). Fix: use a context-aware fold for the claim. Delete a Cf character when both
  neighbours are letters and the next one is lower case (`As­da` becomes `Asda`). Otherwise read it as a space
  (`the​Asda`, `Sarah​O'Brien`). Use this as a third reading in the union. The build note's Leftovers line ("a ZWSP
  inside a name joins the words (blocks)") describes round 1 and is now stale. Correct it.
- L7 (new in round 1, still present): NFKC turns `™`/`℠` into `TM`/`SM` glued to the name. Claim `Tesco™` against evidence `Tesco` false-blocks as
  `TescoTM`. `Tesco™` on both sides already blocks on main. Fix: map U+2122, U+2120 and U+00AE to a
  space before NFKC on both sides.
- L8 (new in round 2): `[^\W\d_]` also matches category No characters such as superscripts and fractions. On the raw
  reading `Trustpilot²` is extracted as one name and false-blocks against evidence `Trustpilot`. On main and round 1
  the trailing `\b` failed there and nothing was extracted. Fix: exclude No from the name letters and let the word end
  before a digit or superscript (`(?![^\W\d_])` instead of the trailing `\b`). This also closes L3 (`Asda¹`, `Asda2`).
- L1, L2, L3, L5 from round 1 and P2-P4 stay open as written above.
