# NEXT: T-368 round 3 (handoff from run b3b1, 2026-12-06T09:00Z)

Branch `p/sme-council-tender-drafting/T-368`, head b8a035eb (code d05f40bb). Not merged.

State:
- Round 1: reviewer CHANGES (C1 honest regression T346-149; C2 "Staff costs" backs "Staff"; C3 gap veto fails open).
- Round 2 (d05f40bb): C1-C3 fixed. Full suite 12317 passed / 0 failed. Re-check 1: sealed T-346 set 94/94 INV block, 39/39 HON block, 0 flips raw and flat; 48 variants clean.
- Re-check 1 verdict CHANGES, one must-fix R1 (reviews/T-368-review.md, "Re-check 1"):
  the C2 claim-words exemption (`cwords` in claimcheck._t_metric_bound) exempts any content word anywhere in the claim, and the clause split on "and" keeps only the last part as metric. New invented exports that block on main:
  - w07 "Turnover per employee aside, turnover rose to £2.97m in 2024"
  - w11 "Electric vehicles and vehicles overall rose to 40"
  - w08 "Contracts lost were few; contracts rose to 14" exports on main and branch (fix too if cheap).
  Probe rows: reviewer scratchpad variants3.json (session scratchpad may be gone; rows are listed in the review).

Round 3 (builder, ~15 min):
1. Exempt a label word only when the claim attaches that same word to the same figure (e.g. "Restated 2023 turnover was £2.41m"). The later figure's label gets no exemption beyond the trend clause's own metric words.
2. Add w07, w08, w11 as block tests (raw and flat, both mark forms) with honest twins; keep h09/T346-149 exporting.
3. Full suite 0 failed on the final code commit; update T-368-build.md Round 3.
Then reviewer re-check 2 (sealed set raw/flat vs main, variants 1-3). Merge only on PASS, fast-forward if main's product code has not moved.
