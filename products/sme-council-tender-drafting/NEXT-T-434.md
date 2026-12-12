# NEXT: T-434 (branch p/sme-council-tender-drafting/T-434, head 462bb9df)

Status: built (69aa0b99), reviewer CHANGES (reviews/T-434-review.md). Do NOT merge yet.

Built: runner.run_one requeues a task once (status queued) on a transient SQLAlchemyError at attempt 1; else failed/internal. 6 unit tests; e2e F3 asserts done. Backend 13756 pass, e2e 21 PASS at 69aa0b99.

To fix (from review):
- C1 extract: extract.py:371-372 `_reset_pack_status` runs before the requeue, so the user can confirm the checklist, then the rerun un-confirms it (extract.py:478 sets status=review unconditionally). Fix: runner helper `will_requeue(error, task)` (same rule as run_one); extract skips its reset when it returns true; extract's final write locks the pack and acts only in a pre-confirm state. Handler-level test reproducing the reviewer's scratch test.
- C2 claimcheck: `finally: finish_check` (claimcheck.py:5313-5323) leaves `checking` before the requeue, so the rerun never sets `ready`. Fix: skip finish_check when will_requeue is true. Handler-level test.
- S3 (do it): a short delay before a requeued task can be reclaimed (e.g. lease_until/not-before a few seconds), so the last attempt isn't spent while the DB is unstable.
- S6 (do it): F3 asserts attempts == 2.
- S1/S2/S4: note in build doc; S1 (settle write lost -> billed call uncounted, still capped at 2) to a follow-up task if not trivial.
Then: full backend suite + full e2e on the exact tree, reviewer re-check, merge.
