# T-301b state (branch p/sme-council-tender-drafting/T-301b, head d2b6b2b1, base main d83dfa7f)

Built by run a639 (2026-12-06), NOT reviewed yet.

## Diagnosis (reviews/T-301b-diagnosis.md on the branch)
All six slice-2 items still exported invented rows on main: a 2/4, b 18/38, c 3/4, d 3/3, e 8/14, f 30/30.

## Done on the branch (block-only, claimcheck.py)
- a: a claim's FY must be in its quote or the quote's own sentence/row (a year-label-only sentence still dates the passage).
- e: the clause holding a date must share a content word with the claim; code numbers must agree (ISO 9001 vs 14001).
- harness recorder.py fixed (crashed on apply_rules' 5th argument).
- tests/test_tender_claimcheck_t301b.py: 18 tests, 9 fail with claimcheck.py reverted to main.
- Suite 12897 passed / 32 skipped / 31 xfailed / 0 failed. Harness vs d83dfa7f: 0 invented flips, 14 invented rows newly block, 0 honest flips.

## Next
1. Reviewer gate on the branch. Ask the reviewer to probe the e rule's risk: it is word-overlap, so a paraphrased honest subject ("accreditation" vs "certificate") now blocks. Fresh honest paraphrase probes needed.
2. On PASS: re-run the full suite on the exact merged tree, merge to main.
3. Leftovers (new slice): b, c, d (~24 rows; table-row rule on the whole-span path, cell-equality _two_col_table); f 30 VOCAB_ONLY rows; slice-1 Lows; run_m3 --dry writing into the live --out dir.

## Round 2 (review verdict CHANGES, M1 plus S1-S4)

Changes in `app/backend/app/tender/claimcheck.py`:
- M1: generic item nouns map to group tokens (`_T301B_GROUPS`: certificate/certification/accreditation/registration/membership/accredited/certified;
  insurance/cover/policy/indemnity). A group token matches only when the claim subject names no specific item (`_t301b_named`: CHAS, ISO, Cyber
  Essentials, SafeContractor, liability type, any 3+ digit code). Literal word overlap is unchanged from round 1.
- Cue words `remain(s) stay(s) still force place` added to `_DATE_CUE_WORDS`; "It remains valid until ..." has no content word, so names no item.
- Step-back: when the date clause holds a generic item noun only ("policy expires 31 March 2027") it now steps back across a comma to see
  "Public liability insurance:" in the same sentence. A date clause that names a specific item, or sits behind and/but/while, still stops the walk.
- S3 done: a claim naming one liability type (public / employers / professional / product) is a clash when the date's sentences name only other
  types. PL-vs-EL date swaps now block.
- S1 (`subject_start`) and S2 (`nums_w` hoisted) done. S4 (`fy_plan_lent_own`) not done: items b/c family.

Tests: `tests/test_tender_claimcheck_t301b_r2.py` (22 honest + 14 invented reviewer probes, 4 helper tests). 40 rows plus 4 helpers pass; with the
claimcheck.py change reverted the helper tests and the honest/invented rows fail.

Numbers (reviewer's 36 probes): honest blocked main 1/22, round 1 10/22, round 2 2/22. Invented exporting main 5/14, round 1 3/14, round 2 1/14.
Block-to-export flips vs main: 0. `probe_t301b.py`: a 0/4, b 18/38, c 3/4, d 3/3, e 0/14 invented exporting (main 8/14); honest blocked 0/9 on all items.
The 2 honest blocks: `table_quality_cert` (table clause holds only "ISO" and the date, "quality certificate" shares no word; fail closed) and
`fy_year_ending_label` (main blocks it too, FY label route). The 1 invented export: `fy_plan_lent_own` (S4).
