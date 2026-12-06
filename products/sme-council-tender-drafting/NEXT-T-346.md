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

## Round 2 (from run 11a0, 13:15Z): reviewer CHANGES on slice A (reviews/T-346-review.md)
Sealed set: 0 flips either form (but 0 blind HON recovered, so recall evidence is only the curated rows). One required fix:
1. `trendparse._parse_claim` (~355-364): words after the trend clause are never checked. After the clause allow only one final STOP:
   `rest = t[e:]; if rest and not (len(rest) == 1 and rest[0].kind == "STOP"): return None`.
   Add the reviewer's 9 fresh tail rows (review item list: "up from ninety the year before", "a tenfold increase", "a rise of a quarter", "almost three times the previous level", "will double next year", "as did turnover", "; turnover fell sharply", +2) as blocking tests, raw and flat. Keep "Staff rose to 82 in 2024." and "In 2024, staff rose to 82." exporting.
2. Then: t346 + t304 files, FULL suite on the exact head, reviewer re-check 1 (sealed set again raw+flat), rebase on main, full suite on the merged tree, merge.
Also fix T-346-build.md: 7 rows left LOST_R4, not 6.

## Status 2026-12-05 (builder, round 2): item 1 DONE on this branch
Tail check added, 9 reviewer rows + export guards as tests, LOST_R4 count corrected to 7 in T-346-build.md ("Round 2 build"). Public attack scripts 0 INV/EDGE block->export raw and flat (6 HON recovered). Full suite 10520 passed, 0 failed. Remaining: reviewer re-check (sealed set raw+flat), rebase on main, full suite on merged tree, merge.

## Status (builder, slice B): BUILT on branch `p/sme-council-tender-drafting/T-346B` (P6, P8, P9, M7; `_T346_SLICES = {"A","B"}`)
See `T-346-build.md` "Slice B build". Public attack scripts raw+flat: 0 INV/EDGE block->export, 0 export->block (HON recovered: p10, r2-18). Four rows left LOST_R4. Remaining: reviewer code review incl. the `_P6_DELIM` tightening, sealed `eval/probes/T-346/` raw+flat vs main, full-suite on merged tree, merge. Slice C (P7 prose pairs) not started.
