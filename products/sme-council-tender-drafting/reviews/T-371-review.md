# T-371 review: F1 labelpairs figure index

Branch `p/sme-council-tender-drafting/T-371` at `ad651cae` vs `origin/main` (`0254703a`). Reviewer: reviewer agent, 2026-12-14.

## Summary

`labelpairs.unbacked` now builds `_figure_index(texts, read_)` once per call:
- `free`: every figure key that has at least one occurrence which is composite or not a pair value in a read run (this includes figures in unread texts);
- `holders`: key -> `(run, pair)` in evidence order.

`_figure_blocked` then does two O(1) lookups in place of the per-figure rescan. Steps 2 and 3 (year labels, stem match) are unchanged in the diff. This is the fix for T-365 review F1. The module still only adds blocks: `unbacked` returns a bool and nothing else changed.

## Equivalence analysis

| Point | Old | New | Same? |
|---|---|---|---|
| Text to read-result lookup | `next(rr for tt, rr in read_ if tt is t)` (first identity match) | `{id(t): r[1]}` | Yes. `texts` is deduped by equality, so each object appears once. `read_` holds those same objects. All of them stay alive for the call, so `id` cannot be reused. The id map is 1:1 with the old identity lookup, and there is no "last wins" case. |
| Unread texts | `starts = set()`, so every occurrence counts as free | `.get(id(t), set())` | Yes |
| Step 1 early return | returns False on the first matching-key occurrence that is composite or not in `starts` | `key in free` | Yes. The predicate is the same and is applied to every occurrence of every key. |
| Holders order | outer `read_`, then runs, then pairs, filtered by key | `setdefault(...).append` in the same nested order | Yes. Each per-key list is the old filtered list. |
| No holders | `return False` | `by_key.get(key, [])`, then `return False` | Yes |
| `Pair.key is None` (time or ratio values) | never equals a claim key | collected under a `None` bucket that is never looked up (`_key` always returns `str`) | Yes. Harmless. |
| Shared holder lists | rebuilt per figure | shared across figures | Yes. Steps 2 and 3 only read `holders`, `run` and `p`, and never mutate them. |
| Exceptions | none in step 1 | none in the index | Yes |

The only behavioural difference is cost. The index is built even when the claim has no figures, which is an O(text) `_FIG` scan on top of `read()`, already O(text). It is negligible, and the output is unchanged.

## Evidence

1. Targeted tests (worktree at `ad651cae`, `/tmp/claude-0/ff84venv/bin/python -m pytest -p no:cacheprovider -W ignore -q tests/test_tender_labelpairs_t371.py tests/test_tender_labelpairs_t365.py`): all pass. The one xfail is the known T-365 H11 (`test_h11_pre_existing_false_positive`, pre-existing, documented).
2. Independent verbatim-reference check (reviewer harness, not committed). I loaded the **unmodified** `origin/main` `labelpairs.py` as a separate module, so the old steps 2 and 3 run as well, not the shared new ones. I compared `unbacked` on:
   - the T-365 twins in raw and flattened form, with pool variants (`None` pool; pool with `None`, `5`, `""`, and an equal-but-distinct string object; empty quote; a truncated-prefix text);
   - 30,000 random cases per seed, using the branch generator plus: 0 to 3 extra texts, equal-but-distinct duplicates, a leading prose text with `07:30` and `1:8`, `None` in the pool, empty quotes, and claims with `[EV-3]` citations.

   Seeds 1 and 2: **60,720 cases, 0 differences, 2,586 and 2,614 blocked** (both paths exercised).
3. Claimcheck suites (`tests/test_tender_claimcheck*.py tests/test_tender_cite.py`; claimcheck is the only app caller of labelpairs): progress reached 100% with 10,486 passed (`.`), 59 skipped, 30 xfailed, 0 `F` and 0 `E` (counted from the progress output; the backgrounded run ended without printing its summary line).
4. Timing under load (4 cores, load average about 4 with the claimcheck suite running in parallel), 3 runs:
   - pathological case: 0.131 to 0.176 s against the 1.5 s bound (about 9x headroom);
   - growth test: 16 KB took 0.0045 to 0.0066 s and 64 KB took 0.015 to 0.030 s, against an effective bound of 0.12 s (4x or more headroom).

## Is the test reference faithful?

`_old_figure_blocked` and `_old_unbacked` in the test match `origin/main` line for line for `unbacked` and step 1, including `tt is t`, the dedup, and the empty-`read_` exit. For steps 2 and 3 the reference calls the **new** `lp._figure_blocked` with a synthetic index `(set(), {key: holders})`. That is valid only because steps 2 and 3 are byte-identical in this diff, and I confirmed they are. It does mean the committed test would not catch a future change to steps 2 and 3, because both sides share that code. The independent verbatim check in Evidence item 2 covers this gap for this review.

## Critical issues

None.

## Suggestions (non-blocking)

- S1 `app/tender/labelpairs.py` `_figure_index`: add a one-line comment saying why `id(t)` is safe. `texts` is equality-deduped and `read_` holds the same objects, which are alive for the call. A future caller that builds `read_` from copies would otherwise silently treat every text as unread, so the step 1 check passes as "free" and the result never blocks. That failure is fail-open in the safe direction (fewer blocks, no export risk), but it would be silent.
- S2 `tests/test_tender_labelpairs_t371.py` `test_evidence_growth_near_linear`: with `small` under 10 ms, the `max(small, 0.01) * 12` floor makes this an absolute 0.12 s bound rather than a ratio test. That is fine for flakiness (4x headroom under load), but the comment overstates what it checks.
- S3 Optional: build the index lazily, on the first claim figure that passes the composite and FY filters, so claims with no figures skip the extra scan. This is a micro-optimisation.
- S4 Optional: type the `index` parameter of `_figure_blocked` (`tuple[set[str], dict[str | None, list[...]]]`). The `holders` dict key type is in fact `str | None`.

## Verdict: PASS

The change is a pure refactor: 0 verdict differences in 60,720 verbatim-reference cases plus the branch's 4,000 seeded cases and twins. It is still block-only, and the claimcheck suites are green. The timing bounds have 4x to 9x headroom under load.
