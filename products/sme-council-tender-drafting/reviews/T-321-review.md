# T-321 code review: linear prefix scans in claimcheck (T-311 security N1, T-311 review S1-S3)

- Branch: `p/sme-council-tender-drafting/T-321`. Reviewed head: `a2e8b419`. Base: main `34e6ae70`. origin/main `fa0b0e74` has not changed product code since then.
- Diff: `app/backend/app/tender/claimcheck.py` (+209/-54), `tests/t321_old_impl.py`, `tests/test_tender_claimcheck_t321.py`, `T-321-build.md`.
- **Verdict: CHANGES.** The rewrite gives exactly the old results: 0 differences in about 5,600 end-to-end probes, including every
  recorded real tender draft. The pound-figure cap fails closed. The full suite is green. But the task's goal is not met:
  `apply_rules` is still quadratic on 30 KB adversarial spans whenever the evidence quote really backs the span. The 30 KB
  timing test passes only because its quote is a few characters long, so the claim never reaches `_counts_ok_in`.

## How it was checked

The probe scripts are in the reviewer scratch space, not in the repo: `tools/gen.py`, `run.py`, `adv.py`, `extra.py`, `timed.py`,
`prof3.py`. "Old" is `app/` from `git archive origin/main`. "New" is the branch worktree. The two were loaded in separate processes
with the same inputs, and each run asserted which `claimcheck.py` it had loaded.

| check | result |
|---|---|
| `tests/test_tender_claimcheck_t321.py` | 59 passed (14 s) |
| full backend suite, `pytest -q -o addopts="" -p no:cacheprovider -x` (xdist not installed, so run serially) | **9026 passed, 2 skipped, 46 xfailed, 0 failed** (19m12s) |
| end-to-end differential, `apply_rules` + `sentence_spans`, comparing span, verdict, reason, decided_by and quote | **0 diffs / 5,566 cases**: 522 real recorded drafts with their model claims from `eval/results/**/*.jsonl` against `library_passages.json`; the same 522 with every claim forced to `supported` and a quote taken from its passage; the same 522 with quote = span (so the deep figure, count and cover paths run); 4,000 fuzzed tender-like texts (cover terms, pound figures, tables, signed cells, `etc. Act`, markers, `style of`, FY tokens). Verdicts exercised: 8,009 supported, 11,928 unsupported, 5,424 unchecked, 2,438 contradicted. 0 exceptions |
| long realistic drafts: 8 real drafts glued into one (4.5 to 21.7 KB), all their claims | 0 diffs; time the same as main (0.07 to 0.98 s) |
| `tests/t321_old_impl.py` against main (AST compare, docstrings and the `_old` prefix removed) | all 8 oracle functions are verbatim copies of main |

## The pound-figure cap (builder deviation 1): verified fail-closed

- `_cover_conflict` returning True makes `figures_supported` return False. Both callers (rule 3 at line 3391, and the unit-lending
  path at line 2872) need True to pass, so over the cap the claim can only lose support, never gain it.
- `_cover_bound` returning False keeps the filler words. That is the T-294 default for any unbound figure, and on main it is
  already the answer for every span whose figures have no cover term.
- Probes, old vs new, with every figure backed by the passage. At 199 and 200 pound figures the results are identical (`cap-*`,
  `capfill-*`, `nokw-*`, `pl-*`, `mixed-*`, `split-*`). At 201 and 300 figures, 4 cases changed, and **all 4 went from supported to
  unsupported**. None went the other way.
- At the cap the cover path costs about 1 s (199 figures: 0.9 to 1.05 s), so the cap of 200 is a sensible bound.

## Critical issue

### C1. `apply_rules` is still quadratic when the quote backs the span; the timing tests do not exercise that path

Probe: a 30 KB span made of one repeated unit, with `evidence_quote` equal to the span and the passage holding the span. That is the
shape of a real long claim the model has quoted. Times are wall clock on the same host, in seconds:

| unit | main 10 KB | branch 10 KB | branch 30 KB | growth on the branch, 3x the text |
|---|---|---|---|---|
| `"vans: 12, "` | 8.58 | 3.58 | **30.4** | 8.5x (quadratic) |
| `"minus 30 "` | 4.53 | 3.51 | **32.4** | 9.2x (quadratic) |
| `"style of ISO 9001 "` | 2.26 | 1.09 | 7.3 | 6.7x |
| `"2025 "` | 15.0 | 0.62 | 3.8 | 6.1x (the note says 0.19 s; that number comes from the short-quote harness) |
| `"- 30 "` | 15.7 | 0.50 | 3.5 | 7x |
| `"2025 / "` | 7.7 | 0.45 | 2.6 | 5.8x |

The branch is faster than main in every row, so nothing regressed. But a 30 KB span still costs 30 s of CPU, which is about the
41 s headline that N1 was filed for. The profile (`adv-minus` and `adv-colon` at 10 KB, all inside `_counts_ok_in`, about 8 s) shows
the cause. These are per-figure loops over whole texts, not prefix scans:

1. `_column_fit` (claimcheck.py:1294, called through `_wrong_column` from `_counts_ok_in` at about line 1069, once for each of the
   claim's figures) recomputes `_table_units(tables)`, `quote_fragments(quote)` and `match_tokens(u)` for every unit at
   lines 1307-1310. None of these depends on `m`. With 1,111 figures that is 3,351 `match_tokens` calls, 11.3 M generator steps and
   4.9 s.
2. `_counts_ok_in`, lines 1086-1093: each claim figure scans all of `cand` (every source figure), and `drop(...)` rebuilds sets
   inside the comprehension. With F claim figures and G source figures that is F x G work: 3.7 to 5.0 M `drop` calls.

**Fix:**
- (a) Compute the units, fragments and per-unit token texts of `_column_fit` once per `(tables, quote)`. For example, pass them in
  from `_counts_ok_in`, or put an `functools.lru_cache` helper keyed on the strings. That is exact.
- (b) In `_counts_ok_in`, index `cand` by key once and precompute `drop(sl)` and `drop(sr)` per candidate. That is also exact.
  When every figure shares one key (`"vans: 12, "` repeated) it is still F x G, so also add a per-span figure cap like
  `_COVER_FIG_CAP`, where over N plain figures `_counts_ok_in` returns False (fail closed). The board task allowed this option.
- (c) Extend `test_apply_rules_30kb_adversarial_span_is_fast` and `test_apply_rules_time_grows_linearly` with a variant where
  `evidence_quote` is the span and the passage contains it. Add units `"vans: 12, "`, `"minus 30 "` and `"style of ISO 9001 "`.
  Better still, follow the T-311 pattern and count `match_tokens` and `_near_words` calls instead of measuring wall clock.
- (d) Correct the timing table in `T-321-build.md`: say that its numbers come from a short-quote harness.

## Suggestions (non-blocking)

- **S1.** Over the cap, the user sees the reason "A figure, year or code in the claim is not in the cited passages.", which is not
  true. A dedicated reason ("too many pound figures to verify") would help a firm fix its draft.
- **S2.** `_last_tokens` residual (builder deviation 2) is confirmed. A 30 KB unspaced `x'liability` chain takes 1.27 s on the
  branch and 0.16 s at 10 KB (about 8x for 3x the text). That is a small constant, but it is quadratic. A walk-back limit with a
  fail-closed "no name" result (break with no words) would be exact only if it is shown that no generic cover name can come from
  more than 4 tokens back. Low priority.
- **S3.** The wall-clock asserts (`< 3.0 s`, `9x`) can flake on a loaded CI host. The `_last_sep` walk counter is the better pattern;
  use it for the other helpers too.
- **S4.** Deviation 3 (`sentence_spans`, `_claimed_targets`, `_covers`) is fine. The running bracket count in `extend()` falls back to
  a recount when a segment shrinks, `taken` reproduces the growing `any()` over `out` exactly, and the `\b` in `_ETC_END` sees the
  real character before `pos`. All are covered by the differential above. S2 (module-wide duplicate-name test with the
  `_FF_SHAPES` allow-list) and S3 (`_FY_HEAD` and `_FY_YY_TAIL` above `_is_year`) are done and tested.

## Verdict

**CHANGES.** Exact equivalence: PASS. Cap fail-closed: PASS. Suite: green. Linear `apply_rules` on adversarial long spans: not met
(30 KB `"vans: 12, "` takes 30 s and `"minus 30 "` 32 s on the branch). Fix C1 (a) to (c), then re-run this review's probes.
