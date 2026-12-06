# T-363 next step (run 6b32 hand-off, 2026-12-06)

State: round 2 pushed at b748e327 (fixes reviewer C1 merged cells/gridBefore, C2 chunking keeps tables whole and splits long ones between rows repeating the header (only for DOCX pages flagged tables:true), C3 question window ends at a newline followed by `|`). Full suite on b748e327: 12828 pass / 32 skip / 31 xfail / 0 fail (-n 4).

Next run:
1. Reviewer re-check 1 of reviews/T-363-review.md against b748e327, in its own git worktree. Re-run the reviewer's own probes (merged n/a, caption row, group header, gridBefore, long lead + 32 rows, 44/60-row tables, S01 2.3), and report honest-export counts main vs branch (the builder did not produce these).
2. Check that the `tables: true` flag cannot be set or forged from non-DOCX uploads and that markdown/txt chunking is byte-identical to main (sealed evidence-map test).
3. On PASS: merge to main only if the full suite is green on the exact merged tree.
Leftovers to file as follow-ups: '|' -> '/' in cells, nested-table text dropped (build note wording wrong), planclaims gap "44 day care places" plan-column claim exports on main and branch.
