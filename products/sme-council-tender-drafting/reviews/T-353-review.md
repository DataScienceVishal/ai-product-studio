# T-353 review: T-351 reviewer suggestions S1, S2, S4, S5 (+ S6 measure)

Reviewer, 2026-12-05. Branch `p/sme-council-tender-drafting/T-353`, head `1d8cb6aa`, merge base `f48bf6a0`. `origin/main` (`953e9bdc`) has moved since then (T-354: `test_cancel_budget.py` and others), but it does not touch any file in this diff, and `git merge-tree` reports a clean merge. The sealed `eval/probes/T-346` was not opened.

**Verdict: PASS**

## Summary
The diff is small and does what the task says. The only production code change is that `kept` in `apply_rules_guarded` is now keyword-only, and both `check_draft` call sites were updated to pass `kept=kept`. Everything else is comments, docstrings and tests. Production behaviour is unchanged.

## Checks and evidence
- **Full backend suite** on the branch tree (app/backend, Postgres 16 via `scripts/test-env.sh`, `/usr/bin/python3 -m pytest -n 8 -q -o addopts=""`): **10682 passed, 25 skipped, 50 xfailed, 0 failed** (613 s). This matches the build note, which reports a baseline of 10681 plus 1 new test.
- **S1: no caller breaks.** I grepped the whole repo except the sealed probes (app, tests, eval, reviews scripts). Every `apply_rules_guarded` call outside `check_draft` passes 4 positional arguments plus keywords:
  - t328 tests;
  - `reviews/T-328-security-probe.py`;
  - `reviews/T-328-security-conc.py`.

  The t328 spy (`def spy(*a, **k)`) forwards keywords unchanged. `reviews/T-351-compare.py` passes `k` positionally, but it does so to `apply_rules`, whose signature did not change. `eval/` never calls the guarded function.
- **S4: the test still proves linearity.**
  - Real code, measured while the full suite was running on 8 workers: min t(4000)=0.093 s, min t(8000)=0.199 s, ratio **2.14**.
  - Quadratic mutant (I monkeypatched `cc._CAP_WINDOW = 10**9` at runtime, so the look-behind scans the whole prefix): 13.6 s / 55.8 s, ratio **4.11**, which exceeds the bound of 3.0, so the test fails as it should.
  - The 1e-3 floor never binds, because the denominator is about 93 ms.
- **S4: the test is no longer flaky.** Four consecutive runs of t287+t351+t328+t346 under `-n 8` all gave 594 passed, 3 xfailed, 0 failed. The test also passed inside the full `-n 8` run.
- **S5: the equivalence test is meaningful.**
  - The test passes on the real code.
  - It also passes with `_ANY_BREAK` aligned to include `\x1c-\x1e` (runtime monkeypatch). That shows aligning the sets changes nothing on `keep_lines` output, which is what the comment claims.
  - The third assertion only holds if `k` contains no `\x1c-\x1e`. That is the actual precondition for the two sets being equivalent.
- **S2:** The docstrings are accurate. Both drivers hand-build the flat passage and call `apply_rules` without `kept`.
- **S6:** Measure-only. The findings are plausible and consistent with `parse_worker.clean()`, which does not strip U+2028/2029. No code change.

## Critical issues
None.

## Suggestions (non-blocking)
- **S7.** `test_any_break_and_rare_sep_neutral` proves equivalence indirectly. Its second assertion (`not any(...) or flat_passage(k) == k`) is hard to read. A direct assertion would say the claim outright: `_ANY_BREAK.sub(" ", k) == re.sub("[\n\r\v\f\x1c\x1d\x1e\x85  ]+", " ", k)`.
- **S8.** The test does not guard the `_RARE_SEP` fallback in `keep_lines`. With the fallback disabled (`_RARE_SEP` set to never match), it still passes, because the flat form stays equal. That is not this test's job, and the T-351 round-2 tests cover the blank-line erasure. The docstring should just not imply more than it proves.
- **S9 (pre-existing, outside the diff).** In `_blank_present_codes`, `_CAP_AFTER.match(s[m.end():])` copies the rest of the string on every match. That is technically O(n²) in bytes copied, although memcpy keeps it below the test's detection threshold. `_CAP_AFTER.match(s, m.end())` (or a bounded slice) would avoid the copy. Worth a follow-up only if spans can get large.
- S6 follow-up still stands: count U+2028/2029 in real PDF/TXT uploads once a corpus exists. Alternatively, have `clean()` map them to `\n`, but that is a behaviour change that needs its own task and review.
