# T-317 security gate: claim checker relaxations (S315-01, S315-04, S315-08)

**Verdict: CHANGES**

Two of the three relaxations now export invented claims that main blocks (findings 1 and 2). The newline-as-ellipsis change
(S315-08) adds no hole that main's `...` ellipsis does not already have, but it carries those holes over to a separator a human
reader does not see as an omission (finding 3).

## Scope and method

- Diff: `git diff main...p/sme-council-tender-drafting/T-317`. The product change is in `app/backend/app/tender/claimcheck.py`:
  `_figures_supported` retries with `_blank_verified_days`, `_column_fit` gains `_full_count_completion`, and `quote_fragments`
  splits on `\n`.
- Threat model: ADR 0002. The adversary is a hallucinating or injected model output (draft span plus `evidence_quote`) trying to
  export a claim the passages do not back.
- Probe: `reviews/T-317-security-probe.py`. It has 47 cases and runs each through `apply_rules` on main and on the branch, in
  separate interpreters, offline, with no model and no database. Run:
  `python -I reviews/T-317-security-probe.py <main app/backend> <branch app/backend>`.
  Lines marked `**` are cases where main and branch differ. Passages are the demo library text taken from the branch's
  `tests/test_tender_claimcheck_t317.py`.
- Branch tests: `pytest -q -o addopts="" tests/test_tender_claimcheck_t317.py` gives **28 passed, 4 xfailed**. I did not re-run
  the full suite (about 560 s); the reviewer gate covers it.

## Probe results (main_block -> branch_block)

| case | main | branch | reading |
|---|---|---|---|
| `day_14oct_employees` "At 14 October 2026 we employed 100 people", quote = 2025/2026 rows | block | **export** | leak (F1) |
| `day_14oct_main_ref` "As at 14 October 2026 our turnover was £3.82m" | block | **export** | leak (F1) |
| `day_14oct_turnover_q2` "Turnover to 14 October 2026 was £3.82m" | block | **export** | leak (F1) |
| `day_invent_14` "turnover in the year to 14 October 2026 was £3.82m" | block | **export** | leak (F1) |
| `day_14oct_employees_no_header_date` (same claim; the `**Date:** 14 October 2026` header removed from the passage) | block | block | shows the root cause of F1 |
| `fc_not_completed` "16 have not completed conflict management training", quote `Conflict management \| Security officers \| 16 / 16 \| 100%` | block | **export** | leak (F2) |
| `fc_all16_security_lic` "All 16 have completed security licence training", quote = conflict management row | block | **export** | quote does not back the claim (F4) |
| `nl_negation_drop` quote "...filed on time and were`\n`qualified by our accountants" (the passage says "were **not** qualified") | block | **export** | F3 (the `...` form already exports on main) |
| `nl_cross_passage` newline quote stitched from E-25 and E-2 | block | export | same as `ell_cross_passage` on main (export), F3 |
| `crlf_sep`, `day_numeric_date` ("31/03/2026"), `fc_16of16_text` ("16 of 16") | block | export | honest, correct |
| `day_*`: wrong day (30 for 31), 31st, two dates, "31 sites" / "31 contracts", fullwidth and Arabic-Indic digits | block | block | the guards hold |
| `fc_*`: chainsaw, pesticide, safeguarding or lone working claimed against the conflict management row; "only 16 of 102"; "failed to complete"; "in 2026" | block | block | the guards hold |
| `nl_*`: digit-only lines (`\n2024`, `\n82`, `\n46`), rows stitched by newline, wrong order, invented second line | block | block | the guards hold |
| U+2028, U+0085, a bare CR or a zero-width space inside the quote | block | block | no split, so nothing is loosened (F6) |
| `fc_never` "16 officers never completed ..."; `ell_negation_drop`; `ell_cross_passage` | export | export | already open on main (F2, F3) |

## Findings

1. **HIGH, new. The day-blanking retry accepts a date taken from the document header, so an invented "as at" date for a figure
   exports.** `_dates_ok` accepts "14 October 2026" because the quote's scope includes the flattened header unit
   (`**Date:** 14 October 2026 | Financial year to 31 March | ...`). `_blank_verified_days` then removes the "14", and nothing
   else ties the date to the figure. Result: "As at 14 October 2026 our turnover was £3.82m" and "At 14 October 2026 we employed
   100 people" export. Both figures belong to the financial year to 31 March 2026; 14 October is the document's date. On main the
   stray "14" blocked these claims. With the header date removed from the passage, the branch blocks again. The yearless-row
   guard does not apply here because both quoted rows carry a year.
   Fix direction: blank a day only when the full date (day, month and year) appears in the quote itself or in the quoted rows'
   own header cell ("Financial year to 31 March", together with the row's year). Never blank for a date found in
   document-metadata units (`Date:`, `Version:`, `Document ref:`). Add these four claims as leak tests.

2. **MEDIUM, new. A negated completion claim exports through `_full_count_completion`.** "16 have not completed conflict
   management training" against a `16 / 16 | 100%` row exports. The claim says the opposite of the source. The check removes
   only the "all" and "complet*" words, and "not" is presumably dropped as a stop word (`_STOP_STEMS`) before the subset test, so
   the negation never reaches the test. Main blocked this claim, though only through the wrong-column rule.
   Fix direction: return False when the clause around the figure contains a negator (not, never, no, yet to, failed, outstanding,
   incomplete). Related and pre-existing: "16 officers never completed ..." exports on main too, because no rule checks negation
   against a full-count row. Track that as a follow-up.

3. **MEDIUM, new surface for a pre-existing class. A newline in the quote now works as an invisible ellipsis.** With `\n`, a
   quote can leave out a negator between two lines of at least 3 words ("were`\n`qualified by our accountants" against "were not
   qualified") and can stitch lines from two cited passages (`quote_in_any`). Both already work on main with `...`
   (`ell_negation_drop` and `ell_cross_passage` export on main). The new risk is visibility: the export's evidence column
   (`export.py:212`) and the UI show a line break, which a council evaluator or the firm's reviewer reads as layout, not as
   skipped words.
   Fix direction: either show the omission (put an ellipsis in place of the newline in the stored and exported quote) or, better,
   reject fragment joins where the skipped passage text contains a negator. That check would close the `...` hole on main too.
   The digit-line rule holds: in every probe, a short line with a digit was still matched and never widened the scope enough to
   back a figure.

4. **LOW, new. `_full_count_completion` compares only the claim words next to the figure with the quoted row.** "All 16 have
   completed security licence training", quoted against the conflict management row, exports: "security" is in the row and
   "licence" falls outside the word window. In the demo library the claim happens to be true (the licence row is also 16/16), but
   the quote does not back it. Claims naming a course with no word in common with the row (chainsaw, pesticide, safeguarding) still
   block. Fix direction: test the claim's course or noun phrase against the row's first cell, not only the near-window words.

5. **LOW, new instance of a pre-existing pattern. The `re.split(r"\s*\n\s*", ...)` call is quadratic on a long run of
   whitespace with no newline.** At each start position, `\s*` runs to the end of the run and then backtracks. Measured cost
   roughly quadruples per doubling of n: 0.003 s, 0.012 s and 0.046 s at n = 2,000, 4,000 and 8,000. `quote_fragments` as a whole
   was already quadratic on main through `_ELLIPSIS`, whose leading `\s*` has the same shape: 0.03 s, 0.12 s and 0.45 s on main
   against 0.03 s, 0.12 s and 0.47 s on the branch. The new call adds about 10%. Nothing in claimcheck caps the quote's length;
   only the model's output-token limit does. Fix direction (not blocking): collapse whitespace runs first (`re.sub(r"[ \t]+", " ",
   q)`) or split on `\n` and strip each line. The same change fixes `_ELLIPSIS`.

6. **INFO, new. Unicode line separators do not split the quote.** U+2028, U+0085 and a bare CR do not split; CRLF does. A zero-width
   space breaks the match, so the claim blocks. All of these fail closed (the honest claim blocks, nothing invented exports), so
   there is no security issue. A quote using these separators simply keeps the S315-08 false flag.
   Fullwidth and Arabic-Indic digits in a date are not blanked into a pass: `day_fullwidth_30` and `day_arabic_31_sites` both block.

## What must change before PASS

- F1: tie day blanking to the quoted rows or the quote, never to document-metadata dates. Add the four `day_14oct*` /
  `day_invent_14` claims as leak tests.
- F2: add a negation guard in `_full_count_completion`. Add `fc_not_completed` as a leak test.
- F3 can ship with a board task, because the same hole is already open on main through `...`. F4 to F6 go to follow-ups.
