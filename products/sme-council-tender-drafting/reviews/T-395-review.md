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
