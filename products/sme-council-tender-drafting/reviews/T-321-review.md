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

## Re-check 2 (reviewer, 2026-12-04, branch head 0e9466ec, origin/main 57c0e9a6 incl. T-326 merged in)

Method: read `git diff origin/main...HEAD` (claimcheck.py, tests); ran `tests/test_tender_claimcheck_t321.py` alone (exit 0, 70
tests); independent scratch harnesses (not committed): timing through `apply_rules`, cProfile, and an end-to-end differential of
the branch `apply_rules` against `git show origin/main:.../claimcheck.py` loaded as a separate module (so it includes T-326
`purpose_phrase_missing`). Full suite not run here (running elsewhere, per the brief).

### (1) Round-1 C1 fixed: linear scaling (seconds through `apply_rules`; 8 / 16 / 32 KB; ratio 32/8, linear = 4x)

Quote = span (the deep count/column path), passage holds the span:

| unit | 8 KB | 16 KB | 32 KB | x | verdict at 32 KB |
|---|---|---|---|---|---|
| `"vans: 12, "` (was 30.4 s at 30 KB) | 0.03 | 0.06 | 0.12 | 4.1 | unsupported (figure rule; cap) |
| `"minus 30 "` (was 32.4 s) | 0.03 | 0.09 | 0.13 | 4.0 | unsupported |
| `"| 12 | 30 | "` | 0.04 | 0.08 | 0.16 | 4.3 | unsupported |
| `"style of ISO 9001 "` (was 7.3 s) | 0.04 | 0.07 | 0.13 | 3.5 | unsupported |
| `"2025 "` / `"2025 / "` / `"- 30 "` | <=0.05 | <=0.07 | 0.11-0.16 | 3.3-5.8 | unsupported |
| `"to review records "` (T-326 rule fires) | 0.04 | 0.12 | 0.21 | 4.8 | unsupported (T-326 reason) |
| `"for operational cover. "` (T-326 `for` tail) | 0.01 | 0.01 | 0.02 | 3.6 | unsupported |
| `"to review "`, `"so as to "`, `"aimed at "`, `"all "`, `"every staff "`, `"not "` | <=0.15 | <=0.40 | 0.26-0.59 | 3.0-5.7 | supported |
| `"x'liability'"` (open item) | 0.26 | 0.91 | **3.53** | **13.8** | supported |

The short-quote variant of all 35 units gives the same picture (all <= 0.41 s at 32 KB, ratios 2.5-6.9) except the same
`x'liability'` row (3.38 s, 13.5x). C1 (a)-(c) are done: `_column_ctx` tokenises once (counting test passes), `_counts_ok_in`
indexes by key and memoises, and the span-length-quote timing tests exist. T-326's `purpose_phrase_missing` is linear (bounded
`{0,60}` tails, windowed `_OFFER_BEFORE`).

**Open item, located (pre-existing on main, not a regression):** the 13.8x row is *not* `_last_tokens`; cProfile puts 3.65 of 4.04 s
in `added_purpose_missing`, and per-regex timing pins it to the `"passive"` cue, claimcheck.py `_ADDED_CUES` (main line 1745):
`\b(?P<s>(?:[\w'-]+\s+){1,3}?)(?:are|is|...)\s+(?:then\s+)?reviewed\b`. In an unspaced run with a word boundary every 1-2 chars
(`a'a'a'...`, `a-a-...`), every start position scans `[\w'-]+` to the end of the run: O(n^2). Worse units than the chain:
`"a'"` 0.80 / 3.02 / 11.53 s, `"x'"` 12.4 s, `"a-"` 11.4 s at 32 KB (14x per 4x). Same on main: `"a'"` 16 KB 3.78 s main vs
3.75 s branch. This is the "added_purpose_missing ~1.3 s at 24 KB" item, but up to ~9x worse than the note says.

### (2) Exact equivalence after the T-326 merge: PASS

- Committed differential tests vs `tests/t321_old_impl.py`: pass (in the 70 above).
- Independent end-to-end differential, branch vs origin/main `claimcheck` (with T-326): 743 recorded drafts from
  `eval/results/**/*.drafts.jsonl` x 3 quote modes (sentence as quote, random passage window, passage head) = 2,229 probes, every
  sentence a `supported` claim, plus 3,000 fuzzed tender-like cases (signed cells, pound figures, FY tokens, `for`/`to review`
  phrases, `x'liability'`, tables): **0 diffs** on (span, verdict, reason, decided_by, quote), 0 exceptions. The probes reach the
  deep rules: 8,417 supported, 4,007 figure-rule, 1,047 quote-too-short, 17 rule 3b (T-239) and 5 rule 3b (T-326) verdicts.

### (3) The 400-figure cap: PASS (fails closed, far from honest drafts)

- `_counts_ok_in` returns False over `_COUNT_FIG_CAP`; its only caller chain is `_counts_ok` -> `return _counts_ok(...)` in
  `_figures_supported` (line 980), a positive gate, so over the cap the claim becomes `unsupported` with the figure reason, never
  `supported`. All 30 KB capped rows above end `unsupported`. `test_count_figure_cap_fails_closed_never_supported` covers it.
- Largest real spans: max figures per claim span over 3,301 recorded spans in `eval/results` (L3/L4 `E*.jsonl`, R*, T*) is **13**
  (L4/E2.jsonl, 241 chars). Even a whole recorded draft (743 drafts) holds at most 48 figures. Headroom about 30x per span.

### (4) Security: remaining CPU DoS path in `apply_rules`

Only the passive-cue regex above. Through `apply_rules` a 32 KB `a'a'...` span costs about 11.5 s per claim and grows
quadratically. Real exposure is bounded upstream: the draft comes from the drafter (4,000 output tokens) and claims from the
checker (`CHECK_CAP` 6,000), so a span is at most about 12-16 KB (about 3-4 s), and it needs a prompt-injected document to make
the model write such text. Every other shape probed (35 units x 2 quote modes) is under 0.6 s at 32 KB. No new path is introduced by
this branch, and the branch is never slower than main.

### Follow-ups (non-blocking; file as one medium task)

- **F1 (medium, security, pre-existing).** Make the `"passive"` cue linear. Simplest fail-closed option: `added_purpose_missing`
  only downgrades, so a span with an unspaced run over about 200 chars can report the cue as unbacked (flag it) without running the
  regex. An exact alternative: run the cue only from token starts, using one tokenisation (the `_tokens_to` pattern), and only
  up to the last `reviewed`. Add timing tests for `"a'"`, `"x'"` and `"a-"` at 8/32 KB through `apply_rules`. Correct
  NEXT-T-321.md: the 1.3 s figure understates it (11.5 s at 32 KB).
- **F2 (low).** Round-1 S1 still applies: over the cap the reason ("A figure, year or code ... is not in the cited passages") is
  untrue. A dedicated reason would help.
- **F3 (low).** Round-1 S3: the wall-clock asserts (`< 3.0 s`, `< 2.0 s`) can flake on a loaded CI host. Prefer work counters.
- **F4 (low).** The pytest `-q` summary line is suppressed in this repo's config, so "N passed" has to come from the exit code or
  `-rA`. Record exit codes in the build notes.

Verdict: PASS

## Re-check 3 (run 89f0)

Scope: `git diff b98ed191 HEAD -- app` (claimcheck.py +27/-5, test_tender_claimcheck_t321.py +43). HEAD 858b24f4; the code matches c3404eb4.

**B1, `_COVER_FIG_CAP` 200 -> 20 (claimcheck.py:697).** Both call sites fail closed when over the cap: `_cover_conflict` (line 898) returns True, so `figures_supported` returns False and the claim is flagged; `_cover_bound` (line 1211) returns False, so the filler words stay. The cap counts only the claim span (`cs`), never the source. Realistic load: I counted `£` figures (`_NUM` group 1) on every line of the product's .py/.json/.md files. The densest real text is a whole library passage (`eval/replay_data/library_passages.json` "2", the financial standing table) with 14. The next densest are 9 (the insurance passage) and 7 (the SPEC price anchors and a turnover table row). Claims are short sentences (claimcheck prompt line 67), so even a claim copying the densest passage word for word stays under 20. Over the cap the only effect is a false flag, never a false pass. `test_pound_figure_cap_fails_closed` now tests exactly 20 (judged as before, False) against 21 (blocked, True), which is a good boundary test.

**B2, `negated_by_evidence` (claimcheck.py:1846-1870).** I checked that the new code gives exactly the old result:
- Dedup on (kind, key): `_hits(kind, key, seg)` reads only kind and key (line 1823-1826), so targets that repeat the same (kind, key) give the same hits. The old `any()` over them adds nothing.
- Loop order: the old code was any() over (target, seg, hit) and the new one is any() over (seg, key, hit). any() of a pure predicate does not depend on order, and `_negates` has no side effects.
- `break` when a segment has no cues: `_negates` only returns True from inside its loop over cues and ends with `return False`. With an empty cue list it is False for every (a, b) and every target in that segment. The cue list depends only on `seg`, not on the key, so leaving the key loop for that segment is exact. `cues` is computed lazily on the first hit, which is also exact because segments with no hits never call `_negates`.
- Other callers: `grep _negates( app` finds only line 1868. The new `cues` parameter defaults to None, and None keeps the old `_NEG_CUE.finditer(seg)` scan, so any future caller gets the old behaviour. The equivalence test's `old_neg` calls `_negates` without `cues`, so the default path is exercised too.
- Typing nit (no change needed): passing `cues` as a list means it can be iterated again. A generator here would have been a bug, and the caller correctly uses `list(...)`.

**Tests.** `test_negated_by_evidence_matches_old_on_random_inputs` runs 4,000 seeded random span/evidence pairs drawn from codes, cues, separators and positive words. It compares against a verbatim copy of the pre-round-4 expression and asserts more than 100 True results, so the negating branch is actually reached and not only the empty one. That tests behaviour, not implementation. The 6-way 30 KB timing test covers the no-cue `break` path ("ISO 9001 " evidence), early True ("not held"), the positive-word guard and the comma guard.

**Run:** `pytest tests/test_tender_claimcheck_t321.py -rA` gives **77 passed in 12.46 s** (all 6 new timing cases and the equivalence test PASSED). I used the caller's full-suite figure for c3404eb4 (9141 pass / 2 skip / 49 xfail / 0 fail) and did not re-run it. Security re-check 1 PASS (30,000-input fuzz, 0 diffs) agrees with this.

No critical issues. The F3 note from earlier still applies: the new timing test uses a wall-clock bound of `< 1.0 s`, which could flake on a slow CI host, although today it runs in milliseconds (0.004 s at 5 KB per the build). This is low priority and does not block.

Verdict: PASS
