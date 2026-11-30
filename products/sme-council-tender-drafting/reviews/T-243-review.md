# Review: p/sme-council-tender-drafting/T-243 (figure rule false flags)

Reviewer: reviewer agent, 2026-11-30. Diff: `git diff origin/main HEAD` (claimcheck.py +44/-2, new test file +38).
Pytest NOT run (shared Postgres in use by the full suite); behaviour checked by importing the module on the branch and the
`origin/main` copy side by side. Spent probe sets (eval/probes/T-242*, T-242b) not opened.

## Verdict: CHANGES

The three target false flags are fixed (£10m vs £10,000,000; "resolved 94% (35)"; "five" vs "5"), and the scale parser
handles k/m/million/bn/billion, mixed case and decimals (£2.3m, £0.1m, £1.1m, £1.2345m all exact). But the change opens
real altered-figure slips that main blocked, and the scaling change creates a new false flag in rule 6 for figures copied
verbatim from the evidence.

## Critical issues

### C1. Cross-kind exemption lets an altered count/percentage through (claimcheck.py `_conflicts`, lines ~193-207)
`missing & extra` only blocks when the quote's extra figure has the same kind as the span's missing one. When the model's
quote carries only a figure of another kind, the row/sentence fallback runs and accepts any same-sentence figure,
whatever it refers to. End to end through `apply_rules` (main = unsupported, branch = supported):

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| "In 2025/26 we resolved 37 complaints within five working days" | "we resolved 94% within 5 working days" | "...we received 37 complaints and we resolved 94% within 5 working days." | unsupported | **supported** |
| "We employ 2,000 staff across the region" | "we now employ 2,100 staff across the region" | "Founded in 2000, we now employ 2,100 staff across the region." | unsupported | **supported** |

More `figures_supported` slips that main blocked: "We resolved 96% of complaints" vs quote "resolved 35 complaints",
sentence "...target 96%" (pct claimed for a target); "Our turnover rose to £12m" vs quote "turnover rose 20%", sentence
"...to £10m; target £12m"; "since 2019" vs quote "for 6 years", sentence "...since 2018; renewed 2019".
This is the exact failure the checker exists to catch (an altered figure in the same sentence) and the "percentages vs
counts in the same sentence" case from the brief.
Why: a tender answer saying "resolved 37" when the firm resolved 35 is a misstatement to a council.
Fix: keep the cross-kind exemption only when the span's missing figure is matched in scope **next to the same
neighbour word** (reuse `_num_in_context`: "37 complaints" ok only if "37 complaints" is in the row/sentence, which it is
here, so additionally require the span's missing figure's neighbour to differ from the quote's figure's role, or simpler:
when the quote has an extra figure of any kind, require the missing span figure to pass `_num_in_context` against the
scope rather than bare `figures_in`). At minimum, add the five cases above as must-flag tests and make them pass.

### C2. `_kind` classes any 1900-2099 number as a year (`_kind`, line ~188)
"2,000 staff" becomes kind `year`, so a quote "2,100 staff" (kind `num`) is no longer a conflict (second row above).
Fix: a year is a bare 4-digit token written without a comma (check the raw text, not the stripped digits), or treat
`year` and `num` as one kind for conflict purposes.

### C3. Rule 6 now flags verbatim scaled pound figures (`_uncovered_invented` / `_num_in_context`, lines ~791-813)
`fact_tokens` now scales "£10m" to 10000000, but rule 6 passes `m.group(0)` of `_NUM` ("£10", without the scale word) to
`figures_in` against evidence that is scaled. Result: a figure copied word for word is "invented".
End to end: draft "Our policy, renewed in March 2025, gives £10m employers' liability cover [E-1].", claim covering only
the first clause (supported), passage containing "...gives £10m employers' liability cover...":
main -> [supported]; branch -> [supported, **unchecked** "No claim covered the facts in this sentence."].
Same for "£2 million" vs "£2 million". `_uncovered_invented("Cover is £10m.", ..., "Cover is £10m.")` main False, branch True.
This is a new false flag of the exact class T-243 set out to remove, and the replay sets did not cover it.
Fix: in `_uncovered_invented`/`_num_in_context`, pass the number plus its scale suffix (e.g. `masked[m.start():sc.end()]`
using `_SCALE.match(masked, m.end())`), or have `figures_in` compare via a helper that takes the match and the text. Add a
rule-6 test with "£10m" in an uncovered clause.

## Suggestions

- S1. Number-word excusal is span-global: "one" ("any one occurrence") excuses every "1" in the quote, "five depots"
  excuses "5 vans". Probe: "We run 14 vans from five depots" / quote "we run 5 vans from our depots" / sentence
  "...with 14 staff" -> branch supported, main unsupported. Excuse a quote figure only when the word and the digit share
  a neighbour word, or drop "one" from `_NUM_WORD`.
- S2. "£10mn" is not scaled (`mn` missing from `_SCALE`); "10 million pounds" (no £) is not scaled. Both stay false flags,
  conservative, low priority.
- S3. `_scaled` uses float; fine for realistic values (checked 2.3, 0.1, 1.1, 1.2345, 1.5bn) but `Decimal` would remove
  the doubt.
- S4. The tests cover only the happy paths for the new exemptions; add must-flag cases for each exemption (cross-kind,
  year-vs-count, word excusal) so the next tuning round cannot widen them silently.

## What is good

- Scaling only on £ figures is the right call (10m = metres test). £10m vs £10k, which main passed (both "10"), is now
  correctly flagged.
- Same-kind drift (93.1 vs 94.6), same-row £5m vs £10m, ISO 9001 vs 14001 and year swaps (2024 vs 2025) still flag.
- Code is small and commented; docstrings explain intent.

## Evidence

Probe scripts (scratchpad, not committed): `probe243.py`, `cmp.py`, `e2e.py`, `e2e2.py`, run with
`PYTHONPATH=app/backend` against the branch module and `git show origin/main:.../claimcheck.py` loaded side by side.
Key output:

```
pct-quote count drift: main=False branch=True
count-quote pct drift: main=False branch=True
2,000 as year: main=False branch=True
word excusal: main=False branch=True
one excuses 1: main=False branch=True
£ vs pct: main=False branch=True
year vs count: main=False branch=True
rule6 'Cover is £10m.' ev 'Cover is £10m.' main invented=False / branch invented=True
apply_rules (£10m uncovered clause): main [supported]; branch [supported, unchecked]
apply_rules ("resolved 37" vs quote "resolved 94%"): main unsupported; branch supported
```

---

# Re-review: commit c0a91e6 (2026-11-30)

Pytest NOT run (the full suite is using the shared Postgres). Checked by loading the branch module and the `origin/main`
copy side by side (scratchpad `rr.py`, `e2e.py`, `e2e2.py`).

## Verdict: CHANGES (one small fix)

### Closed
- C1, C2 and S1: all seven earlier slips are flagged again (count vs %, % vs count, "2,000" read as a year, word excusal
  "five depots", "one" excusing 1, £ vs %, year vs count). In `apply_rules`, "resolved 37" quoted as "resolved 94%" and
  "2,000 staff" quoted as "2,100 staff" now return `unsupported`, the same as main.
- C3: in rule 6, a verbatim "£10m" or "£2 million" is no longer invented. The `apply_rules` case with an uncovered "£10m"
  returns [supported], the same as main. "£10m" against evidence "£10,000,000" is now accepted (main flagged it). "£10m"
  against "£10k" or "£10" is now flagged (main passed both: a slip fixed).
- Targets: £10m vs £10,000,000, "94% (35)", "69 of 97 (71%" and "95% (35 of 37)" are all supported.

### R1 (critical): the derived-% excusal fires on percentages that unrelated span numbers happen to produce (`_derived_pct` / `_conflicts`)
`_derived_pct` accepts a quoted % if it is within 1 point of a/b for ANY two bare numbers in the span, years included.
The fallback then accepts any figure in the same sentence. Main flagged each of these; the branch passes them:

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| "We have 13 vans and 12 depots" (swapped) | "we resolved 92% of complaints" | "We have 12 vans and 13 depots and we resolved 92% of complaints." | flag | **supported** (12/13 = 92.3) |
| "Our 5 supervisors lead 7 crews across 69 schools" | "71% of schools" | "...5 supervisors, 7 crews; 71% of schools rate us good; 69 schools." | flag | **supported** (5/7 = 71.4) |
| "Since 2010 we have served 20 councils" | "served 1% of" | "We served 1% of councils; 20 councils since 2010, 2015 renewal." | flag | **supported** (20/2010) |

How often it fires by chance: with 2, 3 and 4 bare counts (1-200) in the span, a random quoted whole-number % is
excused 1.9%, 5.6% and 10.7% of the time (20,000 random trials each).
Fix (one condition): excuse the % only when the quote itself also holds the numerator or the denominator, i.e. the pair
(a, b) must have a or b among the quote's bare numbers. This keeps "94% (35)" and "69 of 97 (71%" and blocks all three
rows above. The cost: "resolved 95%" quoted alone for a claimed "35 of 37" goes back to being flagged, which is the
conservative way to fail. Add the three rows to `test_review_slips_flagged`.

### Notes (not blocking)
- N1. "We answer within five working days and closed 40 cases" with quote "within 5 working days" and passage "...40
  cases were opened, 38 closed" passes (main flagged it). The number-word excusal itself is correct here. The slip comes
  from the T-235 fallback accepting any figure in the same sentence whatever it refers to, which a quote with no figures
  could always trigger on main. Worth a follow-up task: when the fallback runs, require the neighbour-word test
  (`_num_in_context`) for the span's missing figures.
- N2. Rule 6 skips the neighbour test for a scaled £ figure: an uncovered "public liability cover is £10m" passes when
  the scope says "Employers' liability £10m; public liability £5m". The scope is limited to the quote and its
  row/sentence, so this is low risk. A neighbour test on the scaled text would close it.

---

# Re-review 2: commit ea46cff (2026-11-30)

Pytest NOT run (the full suite is using the shared Postgres). The diff is the one condition: `_derived_pct` now requires
a or b to be a bare number in the quote. Re-ran `rr.py`, `e2e.py` and `e2e2.py` (branch vs `origin/main`, side by side).

## Verdict: PASS

- R1 closed: the three coincidental-% slips (12/13 = 92%, 5/7 = 71%, 20/2010 = 1%) are flagged, the same as main.
- Still flagged as on main: all seven earlier slips (C1, C2, S1), the altered-numerator and altered-count probes, and
  both `apply_rules` slip cases (`unsupported`).
- Targets still supported: £10m vs £10,000,000, "94% (35)", "69 of 97 (71%". Rule 6 with a verbatim "£10m" returns
  [supported] end to end; "£10m" against "£10k" or "£10" is flagged.
- The expected cost, as agreed: "resolved 95%" quoted alone for a claimed "35 of 37" is flagged again (conservative).

## Residual risk (follow-up task, not blocking)
- The quote holds one of the pair AND a coincidental %: "We have 13 vans and 12 depots" with quote "we have 12 vans and
  resolved 92% of complaints" and passage "12 vans and 13 depots ... 92%" -> supported (main: flagged). In random trials,
  with the quote holding one of the counts, a random % is excused 3.8% (3 counts) and 5.5% (4 counts) of the time. On top
  of that the altered figure must also appear in the same sentence, so this is narrow.
- N1 from the first re-review stands ("closed 40 cases" vs "40 opened, 38 closed").
- Both come from the T-235 fallback accepting any figure in the same sentence whatever it refers to. One follow-up
  closes both: when the fallback runs, require `_num_in_context` (same neighbour word) for each span figure missing
  from the quote. The quote's "12 vans" against the claimed "13 vans" would then also be caught. Recommend a board task.
