# Review: T-246 (branch p/sme-council-tender-drafting/T-246, head 34843c6e, base origin/main 005f8a69)

Reviewer: reviewer agent, 2026-11-30. Scope: `git diff origin/main...34843c6e`. That covers `app/backend/app/tender/claimcheck.py` (+159/-34), `tests/test_tender_claimcheck_t246.py` (new, 86 tests), `reviews/T-246-replay.md`, the EVAL.md amendment and NEXT.md. I did not open eval/probes/ (T-247 is sealed).

## Verdict: CHANGES

The scale, spoken-figure, numeric-date, S8, S11, S12 and S14 changes work, and each one mostly makes the check stricter. The suite is green. But both risks the builder flagged turn out to be real silent false passes. In each case an altered figure or period reaches the council unflagged, while main flags it:

1. The S7 change also changes how many distinct years the system thinks the source holds. That reopens the T-245 C1 wrong-period class.
2. The parenthesis exemption matches on value alone. It drops the unit, the noun and the direction, and it lets a "from X to Y" pair be swapped.

## Evidence

- **Full backend suite on exactly 34843c6e** (Postgres 16 studio/studio, python3.13 venv with requirements.txt and requirements-dev.txt, AZURE_OPENAI_* unset, `cd app/backend && pytest -q -o addopts=""`): **2294 passed, 1 skipped, 2 xfailed, 0 failed** (exit 0, 337 s). This matches NEXT.md. The second xfail is the strict S13 known-limit pin.
- **Differential probe.** I ran `figures_supported` on `git archive` copies of origin/main and 34843c6e with 106 identical invented inputs, using no model calls. The cases are listed below as main / head.

### Correct, or stricter than main

- **Scales are exact.**
  - "£3.8m" against "£3,820,000" flags, and so does the reverse.
  - "£3.82m" against "£3,820,001" flags. So do "£3.825m", "£0.1m" against "£10,000", "£3.82m" against "£3.82bn", "£3.82m" against "£3.82", and "3.8k" against "38,000".
  - `Decimal` avoids the float error in 1.1 × 10^6.
  - "2 million records" against "2 billion records" now flags (PASS on main).
  - A bare "10m" is still not scaled.
- **Spoken figures.** Each of these flags on head and passed on main, because main read no figure:
  - "three point nine per cent" against 3.8%, 39% and 3.09%
  - "seventy-one per cent" against 17%, 70% and "seventy-two per cent"
  - "seventy per cent" against 71%
  - "ninety per cent" against "nineteen per cent"
  - "twenty point five" against 20.05%, and "twenty point oh five" against 20.5%
  - "three point nine nine" against 3.9%

  The 95% against "95 percent" symbol drift still flags.
- **Numeric dates, read day first.** "12 March 2026" against "03/12/2026" and "2026-12-03" flags. "12/03/2026" against 12/04/2026, 13/03/2026, 12/03/2025 and "12 April 2026" flags. "03/12/2026" against "12/03/2026" now flags (PASS on main). "2026-03-12" against "12.03.2026" passes, which is correct.
- **Guards unchanged.** 92% against 92 vans flags, and 4.9% against 3.9% flags. "In 2024/25 ... 3.1m" against a two-year passage flags. "Since 2000 trained staff joined" against "Founded in 2000" now flags (S7 as intended). "In 2026 we ran 12 vans" against "Fleet: 12 vans. Year 2026." now passes (S8 as intended).

### Silent false passes: main flags, head passes

| Claim / quote / passages | main | head |
|---|---|---|
| "In 2026 we recorded 3 incidents" / "we recorded 3 incidents" / ["2025 was a hard year: we recorded 3 incidents.", "In 2026 we recorded 7 incidents."] | flag | **PASS** |
| same claim / "recorded 3 incidents" / ["2025 recorded 3 incidents.", "Report for 2026."] | flag | **PASS** |
| same claim / "we recorded 3 incidents" / ["2025 we recorded 3 incidents.", "Report for 2026."] | flag | **PASS** |
| same claim / "we recorded 3 incidents" / ["2025 was a hard year; we recorded 3 incidents. Report for 2026."] | flag | **PASS** |
| "Sickness absence in 2026 was 3.9%" / "Sickness absence" / ["2025 was our baseline year. \| Sickness absence \| 3.9% \|", "Reporting year 2026."] | flag | **PASS** |
| "The team reduced missed collections from 1.2% to 4.1%" / "reduced missed collections" / the test file's own `PAREN` text "(from 4.1% to 1.2%)" | flag | **PASS** |
| "The team increased missed collections to 1.2%" / same / `PAREN` | flag | **PASS** |
| "Missed collections rose to 4.1%" / "Missed collections" / "Missed collections (fell from 4.1% to 1.2%)." | flag | **PASS** |
| "We respond within 4 hours" / "Average response time" / "Average response time (4 days)." | flag | **PASS** |
| "We run 12 vans" / "Our fleet" / "Our fleet (12 depots) is large." | flag | **PASS** |
| "Retention is 1 per cent" / "Retention is" / "Retention is twenty–one per cent." (en dash) | flag | **PASS** |

## Critical issues

### C1. S7 shrinks the set of years the source holds, so the single-year fallback lends one year's figure to another year
`claimcheck.py:146-157` (`_year_ctx`, line 157: `return not nxt or (bool(word) and nxt... in _STOP)`), used by `_years`. That feeds `_single_year` (line 382) and the `years` set in `_dates_ok` (line 372).

- **Why it matters:** `_years` answers two different questions.
  - **On the claim side**, the question is whether a 19xx/20xx number is a year that needs no neighbour word. Being strict here is safe.
  - **On the source side**, the question is whether the cited passages hold exactly one distinct year. A false "no" is safe. A false "one year" enables the passage-wide fallback that T-245 C1 limited for exactly this reason.

  S7 makes `_years` stricter for both questions. A source sentence that opens with its year ("2025 was a hard year: ...", "2025 recorded 3 incidents.", "2025 we recorded ...") no longer counts as a year. The passages then look single-year ({2026}), and last year's 3 incidents is accepted as 2026's. Sentence-start years are a common way for capability statements and annual reports to open a period's paragraph. Main flags all five rows in the table above.
- **Fix:** split the predicate. Keep the strict S7 reading for the span: `_is_year`, `_strip_years(span)` and `mine` in `_single_year` and `_dates_ok`. For the source side, `found` in `_single_year` and `years` in `_dates_ok`, count every 19xx/20xx that could be a year under the T-245 rule (cue word or boundary, followed by nothing, a stop word or an -ed word) or wider. Erring towards more distinct years only costs a fallback. Add the five rows as negative tests with multi-passage `passages`, not the `ok()` default `[ev]`.

### C2. The parenthesis exemption drops the unit, noun and direction, and allows a from/to swap
`claimcheck.py:291-306` (`_parens_after`), `:345` and `:407` (`or (free and figures_in(_fig_text(s, m), free))`).

- **Why it matters:** a claim figure that occurs anywhere in a parenthesis after the quote skips the whole neighbour test. Only its value is compared. The test file's own example sentence then backs:
  - a swapped pair ("from 1.2% to 4.1%" against "(from 4.1% to 1.2%)"), and
  - a reversed direction ("increased ... to 1.2%").

  "4 hours" is backed by "(4 days)", and "12 vans" by "(12 depots)". These are the T-244 coincidental-figure and changed-unit classes, which main flags. Parenthetical breakdowns such as "(12 depots, 40 vans)" and "(from X to Y)" are common in tender evidence.
- **Fix:** make the parenthesis supply only what is actually missing, which is the left neighbour. When the claim figure is in `free`, treat the quote's last words as extra left neighbours of the matching paren figure, and still run the normal rule:
  - if the paren figure has its own words (after it, or a from/to or up/down word before it inside the paren), the claim's words on that side must share one, the same way `_missing_in_context` already compares `cr & sr`;
  - an exemption on value alone is acceptable only when the figure is the whole content of the parenthesis, as in "(£412,000)" and "(71%)". That is the builder's stated motivating case.

  Add the five paren rows from the table as negative tests. The `PAREN` positives in `test_parenthesis_after_quote_backs_the_figure` should still pass, because their claim words match the paren's words.

### C3. Number words joined by an en dash or a non-breaking hyphen yield only the last unit word as a figure
`claimcheck.py:95` (`_NW` joins tens and units with `[\s-]+`) and `:98` (`_SPOKEN_PCT` starts with `\b`).

- **Why it matters:** "twenty–one per cent" (U+2013), or the same with U+2010/U+2011, becomes "twenty–1 per cent". A claimed "1 per cent" then passes against a source that says 21 per cent, where main flags it. Word processors and PDF extraction produce these dashes. The fix is cheap and the failure is a silent altered figure.
- **Fix:** accept `[\s\-‐‑‒–]+` between the tens and units words, and add a lookbehind `(?<![\w‐-―-])` in place of `\b` in `_SPOKEN_PCT` and `_SPOKEN_DEC`. A unit word that follows a tens word through an unhandled joiner is then never read alone. Add the en-dash case as a negative test.

## Suggestions (non-blocking)

- **S15. Performance: two new quadratic scans.** On one long unit (about 2.7k, 5.4k and 10.8k characters), `_norm_words` takes 0.021 s, 0.050 s and 0.187 s on head, against 0.001 s, 0.002 s and 0.003 s on main. `_parens_after` takes 0.013 s, 0.037 s and 0.151 s. The causes:
  - In `_norm_words` (line 444), `re.search(r"(?<![\d,.])(?:19|20)\d\d\s*$", text[:m.start()])` rescans the whole prefix for every function word. Use a fixed window, `text[max(0, m.start() - 12):m.start()]`.
  - `_parens_after` runs `match_tokens` on the whole unit prefix for every parenthesis. Tokenise only a tail of about `len(frags[-1]) + 40` characters.

  Main's `figures_supported` is already superlinear on such input (0.03 s, 0.14 s and 0.49 s), and head adds about 33%. Real units are short, so this is not blocking.
- **S16. `_YEAR_RANGE` uses `\D+` between the years**, so "1999 to 2000 ratio" or "2025:2026" is never a ratio. "1:1 supervision" against "Supervision at 1999 to 2000 ratio." passes (contrived). Restrict the separator to `\s*(?:-|–|to|/)\s*`.
- **S17. `_NUM_DATE` accepts spaced separators,** so "Pupils aged 5-11. 2026 intake" becomes "5 November 2026". I found no false pass (the claim side then needs that date), but `\s*[/.-]\s*` should be `[/.-]` without spaces.
- **S18. "one hundred per cent" and "a hundred per cent" are not parsed.** They pass against 90%, as on main, so this is a pre-existing gap. Add `hundred` support or record it as a known limit.
- **S19.** The T-246 replay report says the recorded data cannot measure these fixes. That is honest. Add C1's sentence-start-year shape to the next sealed set's design note, because it is common in real annual reports.

## What is good

- Exact `Decimal` scaling, and the tightened bare-number scale rule.
- Spoken figures make several old silent passes flag.
- Day-first numeric dates on both sides work, with range checks on day and month.
- S12, S14 and the S13 docstring plus strict xfail are done.
- The new tests have real negatives for every fix, and no earlier test was loosened.

---

## Re-review (head 4b810780)

Reviewer: reviewer agent, 2026-11-30. Scope: `git diff 34843c6e 4b810780` (claimcheck.py +65/-12, test file +59, replay report +7). I did not open eval/probes/.

### Verdict: PASS

C1, C2 and C3 are fixed. Every silent false pass from the first round now flags. Each fix only ever withholds a pass, so none can open a new silent pass:
- **C1:** the loose source-side year count can only make the source look multi-year, which disables the fallback.
- **C2:** `_paren_backs` can only refuse an exemption that head used to grant. A refused figure then goes through main's ordinary neighbour rule.
- **C3:** the dash lookbehind only stops a unit word from being read on its own.

S15 is also fixed: the scans are now linear.

### Evidence

- **Full backend suite on exactly 4b810780** (same setup as above): **2317 passed, 1 skipped, 2 xfailed, 0 failed** (exit 0, 357 s). That is +23 on 34843c6e's 2294, all in test_tender_claimcheck_t246.py.
- **Differential probe.** I ran 154 invented inputs on origin/main, 34843c6e and 4b810780: the 106 from round 1 plus 48 new ones aimed at the new rules.
- **All 11 rows of the round-1 false-pass table now flag on 4b810780**, as on main:
  - the four S7 sentence-start-year cases and the sickness-absence row;
  - the from/to swap and the "increased" reversal against `PAREN`;
  - "rose" against "(fell from ...)";
  - "4 hours" against "(4 days)";
  - "12 vans" against "(12 depots)";
  - the en-dash "1 per cent".
- **New C2 probes.** All of these flag on 4b810780, as main does:
  - ", from 1.2% to 4.1%" with a comma;
  - "12 depots and 40 vans" against "(12 vans, 40 depots)";
  - the U+2011 hyphen "twenty‑one".

  These pass, which is correct: "to 1.2%" and "fell to 1.2% from 4.1%" against `PAREN`, "(£412,000)" as a whole parenthesis, "(12 vans)" and "(4 hours)".
- **Result changes since 34843c6e, other than the 11 fixes.** Only three, all correct:
  - "Staff turnover was 8% in 2025" against ["Staff turnover (8%, 2024).", "Report year 2025."] now flags. Main and 34843c6e both pass it, so this is a new catch.
  - "In 2026 ... 3 incidents" against "2000 bins recorded 3 incidents." plus "Report for 2026." now flags. Main passes it.
  - "21 per cent" against "twenty–one per cent" now passes, as it should.
- **Every other main-to-head difference is an intended round-1 change.** These are the spoken figures, the numeric dates, S7, S8 and S12.
- **Remaining passes that main shares.** Some parenthesis cases still pass on main and on head alike:
  - "rose to 1.2%" against "(down to 1.2%)";
  - "4 hours" against "Average response time (4 days)" when the claim repeats the quote words;
  - "12 vans" against "Our fleet (depots: 12)".

  Each passes through the ordinary neighbour rule, because the claim and the source share the left word. That is the documented shared-neighbour limit and was not introduced by this branch.
- **Performance.** With the same long-unit input as before (2.7k, 5.4k and 10.8k characters):
  - `_norm_words` takes 0.001 s, 0.002 s and 0.004 s (it was 0.187 s at 10.8k);
  - `_parens_after` takes 0.001 s, 0.002 s and 0.003 s (it was 0.151 s);
  - `figures_supported` takes 0.013 s, 0.007 s and 0.011 s.

### Suggestions (non-blocking, carried forward)

- S16 (`_YEAR_RANGE` uses `\D+`), S17 (`_NUM_DATE` accepts spaced separators) and S18 ("one hundred per cent") are still open.
- New, S20: the direction word is still not compared in the ordinary neighbour rule. "rose to 1.2%" passes against "(down to 1.2%)" and against prose "down to 1.2%", on main as well. Worth a follow-up task that compares up/down when both sides have one. Record it as a known limit in the meantime.
