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
