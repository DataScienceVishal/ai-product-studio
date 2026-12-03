# NEXT: T-317b (run 891f hand-off, 2026-12-03)

Branch p/sme-council-tender-drafting/T-317b is NOT mergeable. It holds step 1 only (S315-04 full n/m cell exemption, 9a6119de).
Gates: reviewer CHANGES (reviews/T-317b-review.md, 14 invented flips on reviews/T-317b-attack.py), security CHANGES (reviews/T-317b-security.md, 15 of 47 probe claims flip).
Cause: the label check is one-way (row label words in claim, not claim words in row), so added courses, quantifiers ("some of the 16", "over 16"), modals ("will complete") and tails ("pending", "but it has lapsed") export; any n/n cell reads as "all completed" whatever its column.

Decision (run 891f, per the run-6985 rule "one more gate failure on a fix = drop that fix"): S315-04 is DROPPED. The honest false flag stays (accepted cost). Do not retry without a new signal; if ever retried, the bar is: every content word of the whole claim in the quoted row, past-tense "completed", column header must be a completion column.
Reusable: the 21 must-block leak rows in tests/test_tender_claimcheck_t317.py and both attack scripts are good regression rows for any future work on _wrong_column.
Pre-existing (not from this branch): "16 haven't completed" / curly form / "16 officers never completed" export on MAIN against a 16/16 row. Board T-320.
