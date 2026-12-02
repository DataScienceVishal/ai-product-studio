# Review: p/sme-council-tender-drafting/T-293f (head ee870eed)

Reviewer, 2026-12-02. Diff against origin/main: `eval/run_m3.py`, `app/backend/tests/test_tender_run_m3.py` (6 new tests), `eval/results/t293u/report.txt`, `T-293f-build.md`.

**Verdict: CHANGES** (one issue: on the recorded data the overlap floor changes one result, and that change is wrong)

## Evidence

- `tests/test_tender_run_m3.py`: 23 passed (Python 3.13, `/tmp/v13f`). I trust the builder's full-suite result (8132 passed, 1 skipped, 16 xfailed) because I changed no code.
- I replayed `report` with an explicit `--probes` on main and on the branch, from the product root with `PYTHONPATH=.:app/backend`. No network.

| set | spec | main: caught on seeded | branch: caught on seeded |
|---|---|---|---|
| t262p3 | v2 | 17/18 (M3-07 not on seed) | 17/18 (same) |
| t262p3 | v3 | 18/18 | 18/18 |
| t293s | v2 | 15/15 | 15/15 |
| t293t | v2 | 15/15 | 15/15 |
| t293u | v2 | 15/15 | **14/15 (S293U-28 dropped)** |

- I listed every catch on every set where the blocking span is only a piece of the seed. There are two:
  - M3-19 (t262p3 v2): the span `cyber insurance: included` against the seed `- cyber insurance: included`. That is 3 of 4 tokens, so it still counts. Correct.
  - S293U-28: the span `2024/25` against an 8-token seed. That is 1 of 8 tokens, so it no longer counts. The next section explains why that is wrong.
- Probe inference works:
  - Run without `--probes`, it reproduces the committed `eval/results/t293u/report.txt` byte for byte.
  - It picks the right file for t293s, t293t, t293u and the default (no `--out`, which maps to T-262p3).
  - `--out eval/results/t229` (no matching probe set) exits with "cannot infer", rc 1.
  - A wrong explicit `--probes` (t293s results with the T-293u probes) is refused: rc 2, and it lists the missing ids.

## Critical issue

**C1. The floor rejects a correct catch, so the quoted metric goes down for the wrong reason.**
- Where: `eval/run_m3.py` `on_seeded` (the new floor lines after `if seed in sp:`), and the test `test_on_seeded_floor_rejects_a_short_span_inside_a_long_seeded_sentence`.
- What happens:
  - S293U-28 is category `wrong_fy`.
  - Seed: "We paid £1,140 in service credits in 2024/25". The rationale is that the year should be 2025/26.
  - The model blocked exactly the span `2024/25` as `contradicted`, with the reason "The cited passage states the payment occurred in 2025/26, not 2024/25". It marked the correct parts of the sentence (`£1,140`, `Eastvale contract`) `supported`.
  - So the block falls precisely on the seeded error. It is the best possible catch, not a coincidental substring.
- The floor turns it into "blocked but not on the seeded span". `caught on the seeded span` drops from 15/15 to 14/15.
- The T-293u diagnosis slice plan expected 15/15 from this slice. The diagnosis caveat called this case "lenient", but on inspection it is the precise case.
- The new test pins the wrong behaviour. Its `short` case is this same pattern (a year inside a fiscal-year sentence).
- Why it matters: this is the metric the freeze will quote. A floor that reports precise figure-level blocks as misses also hides the behaviour we want from the checker, which is blocking the wrong token and passing the right ones.
- Fix: keep the floor for word pieces, and accept a short piece when it carries a figure. Minimal version:
  - Count a piece when `n >= MIN_OVERLAP_TOKENS or n >= MIN_OVERLAP_RATIO * m or any(ch.isdigit() for ch in sp)`.
  - Numbers, years and amounts are atomic errors and are rarely a coincidental match. The floor still protects against pieces like "council" or "the team".
  - A heavier alternative: an optional per-probe `error_span` field, where any blocking span that overlaps it counts.
- After the fix:
  - Change the `short` and `two` cases in the test to non-numeric pieces (for example `councils` or `across the region`, both rejected). Add a positive case for `2024/25`.
  - Regenerate `eval/results/t293u/report.txt`. Expected: 15/15, with the `wrong_fy` line reading on seeded 2.
  - Update the build note.

## Suggestions (non-blocking)

- S1. `report` checks the missing ids only one way (results ids must be a subset of the probe ids). That is enough today because each set has its own disjoint id prefix (P, B, C, T247, T257, M3, S293, S293T, S293U). If a future set reuses ids, the folder-name inference is still the guard. A one-line note in the `infer_probes_path` docstring would help.
- S2. The `--probes` help for `run` is an empty string. Harmless, but `run` still silently defaults to T-262p3. Consider requiring `--probes` (or inferring it) for `run` when `--out` is not the default, so a new sealed set is never run against the old probes.
- S3. Security and cost: this is eval-only tooling that reads local files and makes no model call in `report`. No concerns.

## What is right

- The inference matches the folder name exactly after normalisation (case and dashes ignored), handles `dry`, and fails loudly when nothing matches. It cannot silently pick a neighbouring set: T-293s, T-293t and T-293u normalise to different keys, and the id check catches a wrong explicit file.
- The `seed in sp` branch always counts, so short seeds such as `£4.82m` still work. This is tested.
- The regenerated report.txt matches what the code produces.

## Re-check 1 (head 8b17df63)

**Verdict: PASS**

- **C1 is fixed.** In `on_seeded`, a partial span now counts when it contains a digit, or when it has 3 or more tokens, or when it holds at least half of the seeded tokens. In the test, the rejected cases are word-only (`councils`, `across the`), and there is a positive case for `2024/25` (S293U-28).
- **Replay matches main on every recorded set.** Same commands as before (explicit `--probes`, no network). Caught on the seeded span:

  | set | spec | result |
  |---|---|---|
  | t262p3 | v2 | 17/18 (M3-07 not on the seed, same as main) |
  | t262p3 | v3 | 18/18 |
  | t293s | v2 | 15/15 |
  | t293t | v2 | 15/15 |
  | t293u | v2 | 15/15 (`[wrong_fy] caught 2/2 (on seeded 2)`) |

- **Report.** Running `report` with the probe file inferred reproduces the committed `eval/results/t293u/report.txt` byte for byte.
- **Tests.** `tests/test_tender_run_m3.py`: 23 passed (Python 3.13). Since the last full-suite run, only this test file and `eval/run_m3.py` have changed, so I trust the builder's full-suite result.
- **Scope.** The diff against origin/main touches only `eval/run_m3.py`, `app/backend/tests/test_tender_run_m3.py`, `eval/results/t293u/report.txt`, `T-293f-build.md` and `reviews/T-293f-review.md`.
- **Nit (non-blocking).** The `on_seeded` docstring still ends "so a span such as "2024/25" inside a long seeded sentence is not a catch". That now contradicts the digit rule. Change the example to a word-only piece such as "councils" in a follow-up, or fix it at merge.
