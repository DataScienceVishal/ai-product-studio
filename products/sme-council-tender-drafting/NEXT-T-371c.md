# NEXT: T-371c (run 07b8 hand-off, 2026-12-14T03:12Z)

Status: NOT merged. Reviewer CHANGES three times (reviews/T-371c-review.md: C1 shared label nouns, C1b any trailing word, C1c time word leading a label such as "Hours contracted North"). Per DECISIONS 2026-12-14T02:51Z, H11 stays strict xfail on main (fail-closed).

If anyone retries (low value; honest H11 false block fails closed):
1. Start from head 06a3a183 (closed time-unit list).
2. Also require the chain's last value to be followed by a list unit word on its own line/cell (H11's "20 days"); block when flat text can't tell.
3. All probe classes must block in raw/flat/chunked/form-feed: A1-A6, A11, A12, B1-B11, B13, C5, D1, D3, D4, D6, D7 (scripts in reviews/T-371c-probes/).
4. Full backend suite on the exact head, reviewer re-check, then merge.
