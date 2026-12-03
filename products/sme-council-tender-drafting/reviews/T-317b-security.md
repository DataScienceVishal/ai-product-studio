# T-317b security gate: S315-04 exemption `_full_count_completion`

**Verdict: CHANGES**

Attempt 1's F2 (a plain "not") and F4 (security licence quoted against the conflict management row) are fixed, and every leak
row in the branch tests still blocks. The exemption still lets through invented content that main blocks, though. The
row-agreement test (e) only compares the claim words within 2 words of the figure. Any word further away is never checked
against the quoted row. So a drafting model, or injected source text that steers it, can tack an invented course, attribute,
refresher period or qualifier onto an honest "all 16 have completed X" sentence, and that sentence now exports.

## Scope and method

- Code commit 9a6119de vs `main`, `app/backend/app/tender/claimcheck.py` (+35 lines: `_NEGATION`, `_full_count_completion`, and
  one call in `_column_fit`, which `_missing_in_context` and `_counts_ok_in` both reach).
- Threat model (ADR 0002): the adversary controls the draft span and its `evidence_quote`. The goal is to export a claim that
  the cited passage does not back.
- Probe: `reviews/T-317b-security-probe.py`, 47 cases. It runs `apply_rules` on main (from `git archive main`) and on the
  branch, each in its own `python -I` interpreter, offline. Every case cites E-8 with the quote
  `Conflict management | Security officers | 16 / 16 | 100%`. Run:
  `python -I reviews/T-317b-security-probe.py <main app/backend> <branch app/backend>` (venv /tmp/V317).
- Branch tests: `pytest -q -o addopts="" tests/test_tender_claimcheck_t317.py`: **29 passed, 5 xfailed**, which matches the
  build note.

## Probe results

New exports: main blocks these and the branch exports them. Every one states something the row does not back.

| case | claim (all cite [E-8], quote = conflict management row) | what is invented |
|---|---|---|
| `stuff_and_chainsaw` | All 16 have completed conflict management and chainsaw training | chainsaw (source: 4 / 8, 50%) |
| `stuff_pesticide_tail` | ... conflict management training and pesticide application certificates | pesticide (source: 3 / 8) |
| `stuff_every_three_years` | ... training, refreshed every three years | refresher (source: 2 years); a spelled number skips guard (c) |
| `stuff_annual` | ... training and refresh it annually | refresher (source: 2 years) |
| `stuff_distinction` | ... training with distinction | a grade |
| `stuff_cleaners_far` | ... training, including our cleaners | cleaners (the "16 cleaners" leak with the noun moved out of the window) |
| `stuff_all_staff_far` | ... training, as has every member of staff | the whole workforce |
| `stuff_label_scattered` | All 16 have completed management training covering conflict at height | label words in any order satisfy guard (d) |
| `neg_except` | ... training except two | a spelled number plus "except" |
| `neg_pending` / `neg_overdue` / `neg_lapsed` / `neg_expired` / `neg_dropped_out` | ... certificates pending / now overdue / since lapsed / which has expired / or dropped out | contradicts "complete, 100%" |
| `neg_will` | All 16 will complete conflict management training | changes the tense (an honest past fact becomes a future plan) |

Control and context:

- Exported on both (the honest case): `honest_s315_04`.
- Blocked on both, so the guards hold: not, never, none, cannot, lack, "half of", hardly, "planned to"; chainsaw named first;
  "accredited by City and Guilds"; Level three or III; a fullwidth "not"; a Cyrillic "о" in "not" or in the label; a
  Cyrillic or zero-width negator outside the window; fullwidth, Arabic-Indic or superscript digits.
- Exported on both, so not caused by this change: "haven't" with a curly, prime, backtick or fullwidth apostrophe; "not"
  split by a zero-width space, zero-width joiner or soft hyphen; "uncompleted"; "All 16 grounds staff have completed ..."
  (the "Staff trained" header makes the column "right" before the exemption is reached).

## Findings

1. **MEDIUM, new. Words outside the +-2 word window are never compared with the quoted row (`_full_count_completion`, guard (e)).**
   `cs` comes from `_near_words(s, m)` with k=2, so for "All 16 have completed ..." it is only {all, have, complet}. Everything
   after "completed" goes unchecked, and guard (d) only requires the label words to appear somewhere. This is the same class as
   attempt 1's F4, which was fixed only for the case where the stray word was the label. Of the 47 probe cases, 15 move from
   block on main to export on the branch (table above). They include an invented course whose real figure is 4/8, an invented
   refresher period, and widening "16 security officers" to "every member of staff". An evaluator reading the bid would take
   these as backed by the cited matrix.
   Fix direction: test the whole claim, not the window. Every content stem of the claim, with citations, stop stems, `all`,
   `complet*`, `train*` and `cours*` removed, must be among the stems of the quoted row. All five HONEST rows pass that test,
   and every new export in the table fails it except `neg_will`, because "will" is a stop word. For that one, also require a
   past-tense completion verb (completed, have or has completed). Add the 15 rows to `LEAKS`.
2. **LOW, new. Guard (c), "no other figure", sees only digits.** `_spoken` turns number words into digits only before
   "per cent" or "point", so "every three years" and "except two" pass guard (c). Finding 1's fix covers both cases. If the
   window design is kept, treat number words (one to twenty, dozen) and ordinals as figures here.
3. **LOW, new. The `_NEGATION` word list is open-ended.** pending, overdue, lapsed, expired, "dropped out", except, will and
   uncompleted all get past it. A deny-list cannot be complete. Finding 1's whole-claim test is the real control, and the
   list then becomes defence in depth. Separately, the apostrophe class `['’]` misses U+02BC, U+2032, U+FF07 and the
   backtick, and a zero-width character or soft hyphen inside "not" defeats `\bnot\b`. Those exports already happen on main.
   NFKC-normalising the claim and removing Cf characters before both the guard and `_near_words` would close them. That
   belongs with the pre-existing negation follow-up the build note already names.
4. **INFO, CPU.** The helper is linear in claim length: 0.008 s, 0.015 s and 0.030 s at 5k, 10k and 20k extra words. A full
   `apply_rules` call takes 0.16 s and 0.30 s at 2k and 4k repeats. One spot is quadratic: `re.sub(r"\([^)]*\)", ...)` on a
   label cell of n unclosed "(" takes 0.016 s, 0.064 s and 0.176 s at n = 5k, 10k and 20k. That cell comes from the tenant's
   own library table, so this is self-inflicted and bounded. Not blocking. A tempered `\([^()]*\)` makes it linear.
5. **INFO.** The exemption is reached from both `_missing_in_context` and `_counts_ok_in`. It only skips the wrong-column verdict.
   No other rule is relaxed, and pound and percent figures are excluded.

## What must change before PASS

- F1: replace or extend guard (e) with a whole-claim stem-subset test against the quoted row. Add the 15 new-export probe rows
  as leak tests. Re-run the T-293d/e, T-302, T-309, T-316, T-317 and T-318 grids to confirm there are no invented flips.
- F2 and F3 (number words, wider negation and Unicode normalisation) can go to the existing negation follow-up task once F1
  lands, because F1 blocks every new export they cover.
