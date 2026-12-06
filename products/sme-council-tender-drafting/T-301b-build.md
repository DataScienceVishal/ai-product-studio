# T-301b build (T-301 slice 2, branch p/sme-council-tender-drafting/T-301b, from origin/main d83dfa7f)

Diagnosis: `reviews/T-301b-diagnosis.md`. Probe: `eval/harness_t293c/probe_t301b.py`. All six items still exported on main.

## Fixed (items a, b-partial, e)
Both checks are block-only and live in `app/tender/claimcheck.py` (T-301b markers).
- `_fy_unscoped` (in `_figures_supported`): a financial year named in the claim span must be in the quote or its row/sentence scope. A passage
  sentence that is only a year label ("Reporting year 2025/26.") still dates the passage (the T-245/T-293 honest tests need it). Closes a
  (`fy_from_other_sentence_plan_whole`, own and all) and the whole-span FY variants.
- `_date_subject_unbacked` (in `_figures_supported` for a whole-span date, and in `_label_covers` for a date after a covered span, which now makes
  the caller block the sentence): the clause that holds the date must share a content word with the claim's own text; "ISO 9001" vs "ISO 14001"
  code numbers must agree. A subject with no content word is not blocked. Closes e (insurance vs ISO, public liability vs ISO, ISO 9001 vs 14001).
- Also fixed `eval/harness_t293c/recorder.py`: it crashed on apply_rules' 5th arg (`kept`), so the recorded set was partial.

## Numbers
- New `tests/test_tender_claimcheck_t301b.py`: 18 tests (10 invented, 7 honest twins, 1 helper test). With claimcheck.py reverted to main, 9 fail
  (all invented rows that main exports, plus the helper test); the 2 invented rows main already blocked and the honest twins pass on both.
- Full backend suite (`-n 4`, Postgres 16 local): 12897 passed, 32 skipped, 31 xfailed, 0 failed.
- Harness vs d83dfa7f (12009 cases): 0 invented flips in every set (`m-blk/b-exp` 0). Flips main-export to branch-block: slice2 6 (the
  a and e rows, all invented), recorded 8 (my 8 new invented test rows). 0 honest rows flip, 0 errors.
- Probe after fix: a 0/4 invented exporting, e 0/14, honest controls 0 blocked.

## Left over (still export on main and here)
- b, c, d (18 whole-span + 3 own `Year | Target`/prose-qualifier rows + 3 transposed-year rows): needs the table-row rule applied to the whole-span
  path and `_two_col_table` comparing row cells instead of a token substring (reviewer's F1-F3 fix directions in `reviews/T-301-review.md`).
- f: 15 VOCAB_ONLY third-party rows x placements p3/p5 (30 rows) on the T-293b vocabulary route.
- Lows from T-301 slice 1 and `run_m3 --dry` writing into the live dir: untouched.

## Risk for the reviewer
`_date_subject_unbacked` is a word-overlap rule: an honest paraphrase of the subject ("accreditation" vs "certificate") now blocks (fail closed).
Harness shows no such flip on the 12009 cases, but real drafts may.
