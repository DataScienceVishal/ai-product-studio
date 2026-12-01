# T-294 review 5: R4 F1, F2 and S1

Branch `p/sme-council-tender-drafting/T-294` at 8c79b692 (fixes e0a0c488 and 8c79b692), compared with the `origin/main`
worktree. Reviewer: `reviewer` (opus). Offline only.

**Verdict: CHANGES**

## Summary

F1, F2 and S1 close every review-4 row. spot5 now prints all zeros, and adv4 has no clear new export left. The 8 raw adv4 hits
are oracle errors, as the builder says (see below). But a new set aimed at the R4 changes finds **156 clear new invented
exports**, from two generic gaps:

- **G1** (126 rows): the F2 guard only fires when the *next* figure has a `£` sign.
- **G2** (30 rows): S1's joiner list misses "but", "while" and "whereas".

## Bar items

| # | Item | Result |
|---|---|---|
| 1 | 0 clear new invented exports on every set | adv4 0 clear (8 raw = oracle errors). **adv5: 156 clear new.** FAIL |
| 2 | New adversarial set on S1 and F1/F2 | `gen_adv5.py`, 14,280 probes, 21 shapes (see below) |
| 3 | Full suite on the head tree | PASS on rerun (5173 passed, 1 skipped, 19 xfailed). One unrelated /tmp-snapshot flake on the first run, see Tests |
| 4 | Honest fail-closed cost of S1 ("PL insurance, with a limit of £5m") | Acceptable. On 32 honest rows (4 passages x 4 claims x 2 quotes) the branch is **identical to main**. Compared with 4a12cab2, 3 rows that 4a12cab2 exported now block, which is main's behaviour. adv4 honest regressed went from 294 to 201, and adv5 honest regressed is 0 |

## Numbers (branch = 8c79b692; 0 exceptions)

| Set | invented | exp main | exp branch | NEW raw | NEW clear | honest regressed |
|---|---|---|---|---|---|---|
| adv4 | 9,264 | 4,122 | 2,067 | 8 | **0** | 201 |
| adv5 (new) | 13,356 | 3,592 | 2,951 | 198 | **156** | 0 |
| spot5 | 7 rows | all block | all block | 0 | 0 | |
| spot4 | 6 rows | | all block | 0 | 0 | |

I did not rerun g1, g2 and adv in this review. The code change only touches `_forward_tail` and `_bound_cover` binding, and
it only removes bindings. The builder reports 0 new on those sets. Review 4 measured 0 new there before this change.

### The 8 adv4 hits are oracle errors, and I agree they are honest

- r4.19: `£10m of A insurance and £5m, B insurance, and £2m` exports the claim "B £5m". "£5m, B insurance" is the R2
  comma-after label shape, which this branch accepts on purpose. The reading is correct.
- r4.24: `£10m of A insurance, of which £5m is B insurance` exports the claim "B £5m". The source states it directly.

### adv5: how the 198 hits break down

| Family | Shape | NEW | Class |
|---|---|---|---|
| r5.0, r5.1, r5.2 | `We hold £10m{, / with} B insurance {of / at} {€5m, $5m, GBP 5m, 5m, 5 million pounds, 50%, EUR 5m}` | 126 | **G1, invented** |
| r5.11, r5.12, r5.13 | `We hold A insurance {but £5m in reserve / while £5m is held in reserve / whereas £5m is self-insured}` | 30 | **G2, invented** |
| r5.9, r5.10 | `We hold €5m of A and B insurance £5m` / `€5m of A insurance for B insurance £5m` | 42 | ambiguous source ("B insurance £5m" is a common label form), not counted |

## Critical issues

### G1. `_forward_tail` (claimcheck.py:537, :543-545): the F2 guard needs `pound_next`

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `Our public liability insurance has a limit of £10m [E-1].` | `public liability insurance` | `We hold £10m, public liability insurance of €5m.` | block | **EXPORT** |
| same | same | `We hold £10m, public liability insurance of 5m.` | block | **EXPORT** |
| same | same | `We hold £10m with public liability insurance of GBP 5m.` | block | **EXPORT** |

Cause: `pound_next = bool(n2 and n2.group(1))`. When the cover runs straight into *any* following figure (€, $, "GBP", a
bare "5m", "5 million pounds", a %), the label belongs to that figure. The guard does not fire, so the label is still handed
to £10m.

Fix (generic, fail closed): drop the `group(1)` condition. If any number follows the cover with no separator, return None.
The cost is honest shapes like "£10m, PL insurance for 12 vans". They fail closed, which is acceptable.

### G2. `_bound_cover` S1 joiner list (claimcheck.py:577)

| Claim | Quote | Passage | main | branch |
|---|---|---|---|---|
| `We have public liability insurance with a limit of indemnity of £5m [E-1].` | `public liability insurance` | `We hold public liability insurance but £5m in reserve.` | block | **EXPORT** |
| same | same | `We hold public liability insurance while £5m is held in reserve.` | block | **EXPORT** |
| same | same | `We hold public liability insurance whereas £5m is self-insured.` | block | **EXPORT** |

Fix (generic, fail closed): do not keep a denylist of joiners. Bind backwards only when the gap between the cover term and the
figure is in a short allowlist ("of", "at", "is", "was", "limit(ed) of", "of up to", "with a limit of (indemnity of)",
"cover of", ":", "-", and an empty gap). Anything else means no backward binding. This closes "but", "while", "whereas",
"except", "although" and future ones in one rule.

## Tests

The full backend suite ran on the exact head tree 8c79b692 (`pytest -n 4`, Python 3.13, local Postgres 16). See the result
line below, counted from the progress output.

- First run: 5172 passed, 1 skipped, 19 xfailed, **1 failed**. The failure was `tests/test_tender_ingest.py::test_upload_has_no_path_while_the_worker_runs`: its /tmp snapshot saw `tmp*.docx` files from another xdist worker. The test does not touch claimcheck. It passes 3 out of 3 times when the file runs alone.
- Second full run: **5173 passed, 1 skipped, 19 xfailed, 0 failed**, exit 0. Item 3 PASS.
- Suggestion: that test is flaky under `-n 4` because it snapshots the shared /tmp. Point TMPDIR at a per-test directory, or compare only files that the worker creates. This belongs in a separate task, not T-294.

The 10 new tests are fine. `test_r4_comma_list_smoke_no_crash` asserts `in (True, False)`, which is the same smoke pattern as
review 4's S2. Name it as a smoke test or pin the value.

## Files added

- `eval/t294_rereview_harness/gen_adv5.py`. Run it with `run.py` on each tree, then `an_adv.py`.
- `eval/t294_rereview_harness/spot6.py`: the G1 and G2 repros. Main prints `[0,0,0,0,0,0]` and the branch prints `[1,1,1,1,1,1]`.

## To pass

Fix G1 and G2 and add the 6 rows above as must-block tests. Then rerun adv4 and adv5 (and g1, g2, adv, spot4, spot5). The bar
is 0 clear new, with the full suite green.
