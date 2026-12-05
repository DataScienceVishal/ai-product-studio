# NEXT: T-346 slice A (year-column tables)

Branch `p/sme-council-tender-drafting/T-346`. State at 2026-12-05T12:50Z (run 11a0):

- Design: `DESIGN-T-346.md`, reviewer PASS at Re-check 2 (`reviews/T-346-design-review.md`).
- Blind sealed set: `eval/probes/T-346/` (155 rows: 94 INV, 61 HON). Main baseline: INV 84 block / 10 export, HON 38 block / 23 export. **Builders must not open it.** Only the reviewer runs it, raw AND flattened, against main.
- Venv note: the backend needs requirements.txt installed (system python lacks sqlalchemy); build a venv in the scratchpad.

Slice A to build (one run): new pure module `app/.../tender/trendparse.py`, P0-P5 and M0-M7 only (no captions, P8 is slice B), switch `_T346_SLICES = {"A"}`, one call site in `claimcheck._trend_unbacked` (`and not trendparse.backs(span, pool, ...)`), `pool` passed through from `_figures_supported`.
Take the section 11 notes into the body: "flattened" = any two rows share a line (one body row only when flattened; r3x-16-flat blocks); ratio words need X>0 and Y>0; `Limits` guard test scoped to `app/`; N1 digit-bearing tokens outside the clause; N2 cut check before `_norm_odd`.
Gate: reviewer code review + sealed set raw and flattened + T-304-r1, T-293e, T-347-variants, T-347-r1-fresh, T-303 attack scripts: 0 INV block->export vs main; full suite green on the exact merged tree; 5,000-char adversarial timing tests.
Studio Lead decision: preserving newlines in `live_passages` is a separate follow-up (T-351), not slice A.

## Status 2026-12-05 13:00Z (builder): slice A BUILT on this branch
See `T-346-build.md`. Public attack scripts: 0 INV/EDGE block->export raw and flat (6 HON recovered). Full suite 10494 passed, 0 failed. Remaining: reviewer code review, sealed `eval/probes/T-346/` run raw and flattened vs main, merge on PASS. Slices B (P6, P8, P9) and C (P7) not started.
