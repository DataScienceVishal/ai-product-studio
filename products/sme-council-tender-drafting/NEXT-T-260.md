# NEXT for T-260 (handoff from run a55f, 2026-11-30)

State: branch head has the fixes for review round 1 (B1, most of B2, S1, S2, S6) plus main (T-264) merged in. Suite on 1446f06e: 2490 passed, 1 skipped, 2 xfailed.
Re-review (reviews/T-260-review.md, re-review section) is CHANGES with one blocker:

1. **Blocker:** `test_worker_piece_bound_refuses_many_tiny_pages` never reaches the pieces bound, because the quota check refuses first. It still passes with MAX_PIECES_FACTOR=10**9. Replace it with an in-process test:
   - run `parse_worker.main` with `monkeypatch.setattr(pw, "set_limits", lambda: None)` and capture stdout;
   - use the long-stretch test file (quota 6, 9 pieces) with max_pages=6;
   - with the factor patched to 1, expect `too_many_pages`;
   - with the real factor of 5, expect OK with quota 6.
2. **Nit N1 (do it too):** the worker counts piece chars without the "\n\n" joins but the app counts them, so a file at exactly 60 pages can be charged 61. Make the worker measure the joined text.
3. Full backend suite on the final tree, push, reviewer re-review. On PASS, merge to main (check that the merged product tree is identical to the reviewed tree).

Leftovers after merge (new task): S3 page_count vs citation page numbers, S4 deploy advice (launcher or file caps instead of root+CAP_SETUID), S5 temp upload world-readable during parse, S7 char-count consistency.
