# NEXT T-321 (reviewer CHANGES, run 8b17, 2026-12-04)

State: branch p/sme-council-tender-drafting/T-321. Build note T-321-build.md; review reviews/T-321-review.md (CHANGES).
Good: exact equivalence with main (0 diffs in 5,566 end-to-end apply_rules probes incl. 522 recorded drafts; differential tests vs tests/t321_old_impl.py). The >200 pound-figure cap fails closed (4 cases, all supported -> unsupported). Full backend suite on the branch: 9026 pass / 2 skip / 46 xfail / 0 fail.
To fix (review top issue): apply_rules is still quadratic when the quote really backs the span: 30 KB "vans: 12, " 30.4 s, "minus 30 " 32.4 s. _column_fit re-tokenises the quote and tables per figure; _counts_ok_in compares every claim figure with every source figure. Compute the tokenisation once per call, add a fail-closed cap on figures per span, and add timing tests with a span-length quote (the current 30 KB tests use a tiny quote). Also open: _last_tokens quadratic on an unspaced x'liability'x'liability' chain.
Then: reviewer re-check + security gate, full suite on the exact merged tree, merge to main.
Env tip: py3.12 venv with app/backend requirements (system python 3.11 lacks deps); local Postgres via `service postgresql start`, user studio/studio, db starter_dev.


## Round 2 (2026-12-04, after merging origin/main, 59 commits)
Done (app/backend/app/tender/claimcheck.py):
- `_column_fit`: quote/table tokenisation moved to `_column_ctx(tables, quote)` (lru_cache), once per call instead of per figure.
- `_counts_ok_in`: claim figures listed once; source figures indexed by key with stop words dropped once; verdict memoised per
  (key, near words, signed); `seg_fys` uses bisect. New fail-closed cap `_COUNT_FIG_CAP = 400` claim figures per span (over it: not
  backed, never supported).
- `_last_tokens`: texts over 4,096 chars use `_tokens_to` (one cached tokenisation, bisect per call), exact; fixes the unspaced
  `x'liability'` chain.
Timings through `apply_rules` with quote = span, 30 KB: "vans: 12, " 30.4 s -> 0.11 s; "minus 30 " 32.4 s -> 0.11 s (both hit the cap, so
unsupported). Just under the cap (399 figures, ~4 KB): 0.1 s. `x'liability'` chain, 44 KB `_cover_conflict`: 0.58 s -> 0.11 s.
Equivalence vs main's claimcheck (scratch harness, not committed): 740 recorded drafts x 3 quote modes = 2,220 probes + 4,000 fuzzed
tender-like cases (tables, signed cells, pound figures, FY tokens): 0 diffs on span, verdict, reason, decided_by, quote. Existing
differential tests vs tests/t321_old_impl.py: pass. tests/test_tender_claimcheck_t321.py: 70 passed (11 new: span-length-quote timing,
cap fails closed, tokenise-once call count, `_tokens_to` exactness, chain timing).
Behaviour change to review: spans with more than 400 figures are now never supported by the count test (year figures count too).
Remains: `added_purpose_missing` is still quadratic on the chain (1.3 s at 24 KB; regex cue scan, not touched); reviewer re-check;
security gate; full suite on the merged tree (see below if recorded); merge to main.

Suite on this tree (venv py3.13, local Postgres): tests/test_tender_claimcheck*.py 6882 passed, 46 xfailed, 0 failed (progress dots; pytest -q summary line was suppressed). Full backend suite not completed: it needs reportlab, hypothesis and fakeredis (installed into the scratch venv); ran about 4 percent in 100 s, so about 40 min. Still to run on the merged tree.

## Round 3 handoff (run 757c, 2026-12-04T10:05Z)
- Main (incl. T-326) merged into the branch clean at 0e9466ec. FULL suite on 0e9466ec: exit 0, 9134 pass / 2 skip / 49 xf / 0 fail.
- Reviewer re-check 2: PASS (reviews/T-321-review.md): linear on 35 shapes at 8/16/32 KB, 0 diffs vs main on 2,229 + 3,000 probes, 400-figure cap fail-closed (largest real span 13 figures). Pre-existing on main: the `passive` cue in added_purpose_missing is quadratic (32 KB "a'a'..." 11.5 s).
- Security gate: CHANGES (reviews/T-321-security.md). Safe vs main (nothing slower, caps fail closed) but N1 not closed:
  - B1 `_COVER_FIG_CAP` 200 too high (199 figures + 1,700-char passage 9.0 s). DONE in this round: cap lowered to 20 (19 figures now 0.22 s); t321 test file green. Full suite NOT rerun after this one-line change.
  - B2 (also on main) `negated_by_evidence` checks every repeat of a code ("ISO 9001 ") against every evidence hit: 30 KB span + six 1,700-char passages 105 s. Fix: dedupe targets on (kind, key), scan negation cues once per segment, or cap and block. TODO.
  - Medium (also on main): `_ELLIPSIS` leading `\s*` in quote_fragments (11.5 s on 29,000 spaces), quote_big_enough regex (~3.5 s on 30 KB of "£"/"-"). Lows L1 `_CELL_END`/`_CELL_SIGN_R` `\s*%?\s*` quadratic (fix `\s*(?:%\s*)?(?:\||$)`), L2 added_purpose_missing passive cue (reviewer's F1), L3 no CPU guard.
- Next run: fix B2 (+ the passive cue if cheap), timing tests with app-sized passages, full suite on the exact tree, security re-check, then merge. Mediums/lows not fixed go to a follow-up task.

## Round 4 (run 89f0, 2026-12-04T10:50Z)
- B2 fixed at c3404eb4: `negated_by_evidence` dedupes targets on (kind, key) and computes `_NEG_CUE` matches once per segment
  (`_negates` takes an optional precomputed cue list). 5 KB "ISO 9001 " span + six 1,700-char passages 22.6 s -> 0.004 s; 30 KB
  0.012 s; "Cyber Essentials " 4.2 s -> 0.002 s. Random fuzz vs the old loop: 20,000 inputs (scratch) + 4,000 in the test, 0 diffs.
  t321 test file 77 passed. Full suite on c3404eb4 running; security re-check 1 running.
- Not done here (pre-existing on main, follow-up task): M1 `_ELLIPSIS`, M2 quote_big_enough, L1 `_CELL_END`, L2 passive cue, L3 CPU guard.
