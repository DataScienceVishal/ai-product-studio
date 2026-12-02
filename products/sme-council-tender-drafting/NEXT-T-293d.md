# T-293d state (branch p/sme-council-tender-drafting/T-293d), run e0dd 2026-12-02T19:05Z

## Done
- Review C1/S1 (reviews/T-293d-review.md): `_column_fit`/`_wrong_column` bind a bare-cell figure to its column header (row-restricted to
  the quote; years and n/m tokens skipped); ref digits fail closed when the code is followed by a source count noun (S1) or when
  another counted figure is weakly backed. Re-check 1 fixes: `_ref_row_fit` (code's own row, whole-token code match, positional
  cells via `_pcells`, header via shared `_header_unit`, single-figure cell, claim names must be in that row).
- Tests: sections 3-4 of tests/test_tender_claimcheck_t293d.py (fail on the pre-fix trees).
- Suite at 0978e1a4: 7963 passed, 1 skipped, 16 xfailed, 0 failed (exit 0). Harness vs origin/main: 0 invented flips in every set;
  grid flips = the known honest M3-11, M3-35, S293-06; recorded flips = the intended honest ref-code rows.

## Done (re-check 2 fix)
- C3: `_ref_row_fit` now needs the figure's head noun (`_head_noun`: last word of the noun phrase after the figure, else last content
  word before it) in the chosen column header; several headers holding it: the one sharing most claim words, a tie is not backed;
  fails closed when another claim word (not the head) names a different column. attack-r2 rows 12/13 block; row 52 now exports.
  Tests: TOT/OWN rows in R1_BLOCK / R1_HONEST (4 fail with the fix reverted).
- Suite 7969 passed, 1 skipped, 16 xfailed. Attack scripts: r2 0 invented exports; r1 5 and original 1 export, all identical to main
  (no ref code, pre-existing `_bare_cell` hole, not newly exported). Harness (/tmp/h293d_r2, origin/main): 0 invented in every set.

## Done (re-check 3 fix)
- `_ref_row_fit`: the claim's head noun must equal the column header's own head (last content stem; "Hired vehicles" is vehicles), so a
  modifier taken as head (trim, before-figure head) matches no column. r3 rows 1-3, 11, 12, 14, 15 added to R1_BLOCK (7 fail with fix reverted).
- Run: claimcheck test files 5976 passed, 16 xfailed; attack, -r1, -r2, -r3 scripts: no new invented export vs main (r3 row 29
  `30 hired staff vehicles` still exports, borderline per reviewer; r1 5 / original 1 are the pre-existing no-ref-code holes).

## Done (row 29 fix, commit 04fc496e)
- `_head_run` (new; `_head_noun` = its last word): `_ref_row_fit` now requires EVERY content word of the head-noun run to be in the chosen column
  header (`30 hired staff vehicles` blocks; over-blocking such as `12 vehicles daily` accepted). R1_BLOCK +4 rows (row 29, hired depot vehicles,
  hired staff owned vehicles, 12 owned fleet vehicles); all 4 fail with the fix reverted; R1_HONEST unchanged and passing.
- Attack scripts (branch vs origin/main): original 1 export (SITE-1500, pre-existing), r1 10 export / r2 0 / r3 0 invented exports; none blocks on main
  and exports on branch. r3 output differs from the previous commit only in row 29 (now blocked); r2 identical. No honest row changed.
- Full suite on this tree: 7980 passed, 1 skipped, 16 xfailed, 0 failed (`pytest -o addopts="" -n auto`, 312s).
- Harness vs origin/main (/tmp/h293d_r4): 0 invented in every set; grid 5 flips (M3-11, M3-35, S293-06 honest), recorded 16 (intended honest ref-code rows).

## Done (re-check 4 fix, code commit 486729cf)
- `_head_run`: before-figure noun is not backed (returns []); a stop word skipped before the run, or a run ended by "than", fails closed. New `_lead_words_ok`
  (raw claim: only "of / its / the" may stand between the figure and the run, since `_norm_words` blanks in/on/at/for/by/to/with). `_ref_row_fit`: the run must
  EQUAL the chosen header's content stems (not subset).
- Tests: R4_BLOCK (16 rows incl. r4 1-4, 5, 9, 11-14, 17, 27-29, 31, 36), R4_OVERBLOCK (3), R4_HONEST (3) in tests/test_tender_claimcheck_t293d.py; 18 fail with the fix reverted.
- Over-blocked honest rows (documented, none were in R1_HONEST so none moved): `hired vehicles 30`, `employs staff of 30`, `30 sub-contracted vehicles` (r4 46, 48, 49; r4 52 `30 Hired vehicles` pre-existing).
- Attack scripts vs origin/main: no invented row blocks on main and exports on the branch (all 5 scripts). r4 still exports row 16 (`has no 30 hired vehicles`), which exports on main too.
- Full suite on the committed tree: 8002 passed, 1 skipped, 16 xfailed, 0 failed. Harness /tmp/h293d_r5 vs origin/main: 0 invented flips; grid 5 (honest), recorded 16 (honest).

## Open (still to do)
- Reviewer re-check 4, merge on PASS.
- Optional: row 64 label form; rows 55/56 capitalised header words.

## Env (fresh container)
`uv venv -p 3.13 /tmp/v13 && uv pip install -p /tmp/v13/bin/python -r app/backend/requirements-dev.txt pytest-xdist`;
`service postgresql start`; create role studio/studio superuser and db starter_test.

## Run a526 (2026-12-02T21:00Z): re-check 4 fixed, re-check 5 CHANGES -> switch to allowlist
- 04fc496e: row 29 fixed. Re-check 4 (80bb06c1) CHANGES, 15 rows; fixed at 486729cf (head run == header stems, noun-before-figure
  not backed, `_lead_words_ok`). Suite 8002/1/16xf/0 exit 0; harness 0 invented; attack r0-r4 0 invented flips.
- Re-check 5 (1aca25d9, reviews/T-293d-review.md Re-check 5, reviews/T-293d-attack-r5.py): CHANGES, 24 invented rows block on main
  and export on the branch, all on the ref-code path: punctuation before a linking word, header stop words dropped (Not-owned, Once-hired,
  Staff per vehicle), trailing qualifiers ('per shift', 'or more', 'if needed'), stem collisions (training/trained).
- DECIDED (run a526, same as T-293b re-check 8): the denylist-style patching is not converging. Replace the ref-code relaxation with a
  FAIL-CLOSED ALLOWLIST. The ref-code path backs a figure only when the text right after the figure is, word for word (case-insensitive,
  plural 's' only, single spaces/one hyphen form as in the header), exactly the column header's full text, optionally preceded by
  'of'/'of its'/'of the', and followed only by end of sentence ('.', ')', end, or ', ' + next clause with no further figure). Nothing
  before the figure except the existing verb frame. No stemming, no stop-word removal in either direction. Everything else: not backed.
- NEXT: build that allowlist (keep all R1/R4 tests; add r5 1, 4, 8, 12, 14, 16, 17, 20, 21, 23, 26 to block tests), attack r0-r5 0
  invented flips vs main, harness 0 invented, full suite exit 0, reviewer re-check 6, merge on PASS. Honest over-blocks are acceptable.

## Run 16e0 (2026-12-02): fail-closed exact-header allowlist built (code commit ae2ba8bd)
- `claimcheck.py`: `_ref_row_fit` no longer compares stems/head runs. New `_header_phrase` (compiled regex of the header's full text: case-insensitive,
  plural 's' only, single spaces, hyphens literal, optional leading "of" / "of its" / "of the", then ")"? + end of sentence or ", " + a clause
  with no digit) and `_raw_after_ok` (every standalone raw occurrence of the figure, outside ref codes, must be followed by that phrase).
  The column is the one header that matches; exactly one must, its cell must be the single figure, row/code/names/width checks as before.
  Deleted `_head_run`, `_head_noun`, `_lead_words_ok`. The "other claim words name another column" check went with them (the allowlist leaves no free words).
- Tests (tests/test_tender_claimcheck_t293d.py, 124 pass): all R1/R4 rows kept. New R5_BLOCK (all 32 r5 invented rows incl. 1, 4, 8, 12, 14, 16, 17, 20, 21, 23, 26),
  R5_HONEST (5), R5_OVERBLOCK (3), OVERBLOCK6 (1). With the previous claimcheck.py reverted: 29 failed / 95 passed (26 of them r5 block rows); with the fix 124 pass.
- Moves: R4_OVERBLOCK `runs 30 sub-contracted vehicles` (Sub-contracted vehicles) is now an exact header match, so it exports: moved to R4_HONEST.
  Old HONEST `Eastvale (REF-0042) runs 12 vehicles and employs 30 staff` no longer matches (" and employs ..." is not on the allowlist): moved to OVERBLOCK6 (over-block).
- Over-blocks (honest, stay weak as on main): `12 vehicles and employs 30 staff`, `30 the hired vehicles`, `30 staff at its depot`, `30 hired vehicles (all diesel-free)`,
  r2 `vehicles 12, staff 30`, r3 `12 owned vehicles and 30 hired vehicles`, r3 `Northgate (REF-004) ...` shape `Eastvale (REF-30) runs 12 vehicles`, plus the r4 ones (hired vehicles 30, staff of 30, 30 Hired vehicles).
- Attack scripts r0-r5, branch vs origin/main: 0 rows block on main and export on branch (r0 38, r1 63, r2 66, r3 37, r4 90, r5 85 rows).
- Harness /tmp/h293d_r6 vs origin/main: 0 INVENTED in every set; grid 5 flips (honest M3-11, M3-35, S293-06); recorded 26 flips (all honest exact-header ref-code rows).
- Full suite (`pytest -o addopts="" -n auto`, app/backend): 8041 passed, 1 skipped, 16 xfailed, exit 0.
- NEXT: reviewer re-check 6; merge on PASS.

## Run (re-check 6 CHANGES fix, code commit 5a63c4c2)
- Left half: every standalone raw occurrence of the figure must be preceded by `(?:\)|\b[A-Z]\w-*)\s(?:employs|runs|operates|has|covers|holds)\s` right up to the figure
  (`_LEAD_FRAME`), so comparators, negation, tense, modifiers, `lost/cut`, `>`/`~`/`+` block. Tail: only `)?` then `.` or end (comma clause dropped).
  Plural: `_header_word` adds s/es; a trailing single s may be dropped only if >3 letters remain (Class never matches clas).
- Tests: 181 pass in test_tender_claimcheck_t293d.py (R6_BLOCK 53 rows = r6 invented rows minus r6 37, 52-54 which export on main too; R6_HONEST 4). With the old claimcheck.py: 37 failed.
- Moved to over-block: `employs 30 staff, as the depot grew` (R5_HONEST -> R5_OVERBLOCK).
- Attack r0-r6 vs origin/main: 0 invented rows block on main and export on branch. Honest newly blocked vs main: r2 `vehicles 12, staff 30`, r3 two rows (as before).
- Harness /tmp/h293d_r7: 0 INVENTED all sets; grid 5 honest flips; recorded 28 (honest). Full suite 8098 passed, 1 skipped, 16 xfailed, exit 0.
- NEXT: reviewer re-check 7, merge on PASS.

## Run (re-check 7 CHANGES fix, code commit c8d32cc4)
- `_raw_after_ok` now anchors the whole lead: text before each figure must match `(?:\A|[.;]\s+)<Name>\s(?:\(<CODE>\)\s)?<verb>\s\Z`, Name = the first cell (or a
  "Contract..." header cell) of the code's row, CODE = the claim's own code found in that row, escaped, case-insensitive. `_LEAD_FRAME` removed.
  `_header_word` adds no s/es to a word already ending in s; the tail takes `)` only when the text before the figure has an unclosed `(`.
- Tests: 191 pass (R7_BLOCK = r7 6, 10, 11, 12, 15, 17, 18, 22, 42, 44; all block now). With the previous claimcheck.py: 10 failed.
  Moved: R6_HONEST `holds 30 classes` -> `holds 30 class` (header Class; plural es no longer added to a word ending in s).
- Attack r0-r7 vs origin/main: 0 invented flips. Harness /tmp/h293d_r8: 0 INVENTED; grid 5, recorded 28 (honest). Full suite 8108 passed, 1 skipped, 16 xfailed, exit 0.
- NEXT: reviewer re-check 8, merge on PASS.

## Run fcf5 (re-check 8 CHANGES fix, code commit 723b85d5)
- Ref path only, in `claimcheck.py`: tail now `\s*\.?\s*\Z` (after the `)` allowed only for an unclosed `(`); cell is the bare unsigned figure (no `-`, minus, en dash, em dash); subject name = cells[0] or a header that fullmatches `contract( name)?`; lead anchored at `\A` only (no `[.;]\s+`).
- Tests: `test_tender_claimcheck_t293d.py` 205 pass (R8_BLOCK = r8 29, 30, 67, 68, 71-79, 81 = 14 rows). With the previous claimcheck.py: 14 failed, 191 passed. No row moved to over-block.
- Attack r0-r8 vs origin/main: 0 invented rows block on main and export on branch. Honest newly blocked vs main: r2 2, r3 4, r8 2 (H4 `Eastvale employs 30 staff (REF-0042)`), all over-blocks.
- Out of scope, not fixed: `_bare_cell` signed-cell hole on main (r8 65, 66: `-30`/`−30` under Net hires / Staff change export on both trees).
- Full backend suite: 8122 passed, 1 skipped, 16 xfailed, 0 failed.
- NEXT: reviewer re-check 9, merge on PASS.

## Run (re-check 9 CHANGES fix, code commit 55f93168)
- `_ref_row_fit`: cells[0] names the contract only when column 0's header is empty or fullmatches `contract(?: name)?|client|project|name` (case-insensitive); other name source unchanged (`contract( name)?` header). `Contracting authority`, `Status`, `Subcontractor` give no name (r9 1 now over-blocks).
- Tests: 207 pass in test_tender_claimcheck_t293d.py (R9_BLOCK = r9 2, 3). With the previous claimcheck.py: 2 failed.
- Attack r0-r9 vs origin/main: 0 invented flips. Only EDGE r9 7, 8 (`[NEEDS FIRM INPUT ...]` markers blanked by strip_marks) block on main and export on branch, as the reviewer classed them; follow-up.
- Full suite 8124 passed, 1 skipped, 16 xfailed, 0 failed.
