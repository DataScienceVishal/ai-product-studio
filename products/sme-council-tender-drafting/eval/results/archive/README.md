# Archived eval results

- `T1-extract-v1-20261128.jsonl`: first live T1 run (run 430c, T-219 slice 1, 2026-11-28). Extract-only plan and extract prompt v1; exposed the free-text `kind` bug fixed in T-220. Superseded by the T1 re-run with prompt v2 (T-223). Its ledger rows stay in `eval/ledger.jsonl`. Kept, not deleted, per T-223.
- `T1-extract-chunkbug-20261128.jsonl`, `T2-extract-chunkbug-20261128.jsonl`: extract rows from the T1 re-run (run 3b81, T-223) and T2 (run 32d3) recorded while the harness `_extract` kept only the last chunk's items (T-225 bug, fixed on main). Invalid as evidence of extraction quality or stability; moved here (run 7ebd, T-219) so `eval/run.py` re-runs those items. Draft rows and the drafts sidecars stay in place; ledger rows stay and count against the cap.
