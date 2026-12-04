# T-330 review: claimcheck T-327 follow-ups (`purpose_phrase_missing`)

Branch `p/sme-council-tender-drafting/T-330`, head `36e15395`, against `origin/main`. Offline, no model calls.
Reviewed in a detached worktree at `36e15395`. The shared checkout was switched to `main` partway through, so every number below comes from the worktree.

**Verdict: CHANGES**

## Summary

The four intended changes work on their own cases:
- Compounds now need every part backed, except free modifiers like short-notice and low-cost.
- Determiners after `purpose(s) of` are consumed.
- In `for X, Y and Z`, the later items are tested too.
- A leading `if` or `whenever` is dropped.

All 8 misses from the T-327 re-check now flag. `probe327_r1.py` catches 12 of 14 attacks (main: 10 of 14). The two it misses are the vacuous-suffix cases that were deliberately left alone. `probe327.py` gives the same result on both trees, and so do the T-327 timing probes (all under 0.03 s).

There are two blocking problems:
1. The new list matcher is **quadratic**. A crafted 30 KB span takes 3.6 s, or 35 s with a closing `and`. Main takes 0.015 s.
2. The one new honest-draft flag is a **false block**.

## Critical issues

### C1. `_FOR_LIST` rescans to the end of the sentence for every `for` tail: O(n^2) CPU (claimcheck.py:2123, 2163-2169)

`_FOR_LIST.match(text, m.end())` runs once per `_FOR_TAIL` match, and the list can run to the end of the sentence. List items can themselves contain `for X`, so in `for cover, for cover, ...` each of the ~2,700 tail matches walks the rest of the text. When a closing `and z.` makes the list match, every match also splits and tests about 2,700 items.

| input (`purpose_phrase_missing`, evidence 2 sentences) | main | branch |
|---|---|---|
| `"for cover, " * n`, 15 KB | 0.008 s | 0.85 s |
| `"for cover, " * n`, 30 KB | 0.015 s | **3.6 s** |
| `"for cover , " * n`, 30 KB | 0.014 s | **3.3 s** |
| `"for cover, " * n + " and z."`, 15 KB | 0.007 s | 7.7 s |
| `"for cover, " * n + " and z."`, 30 KB | 0.015 s | **34.9 s** (2,727 flags) |
| `"for cover vans, "`, `"for a-b-c-d "`, `"for the purpose of the "`, `"for if "`, 30 KB | <= 0.01 s | <= 0.03 s |

The bar is < 0.5 s on 30 KB. `test_adversarial_list_and_compound_input_is_linear` misses this because its list inputs start with `a`, a determiner. `_FOR_TAIL`'s negative lookahead rejects those, so the list path never runs (`"for a, " * 6000` takes 0.001 s).

**Fix (either works):**
- Bound the list, for example `{0,8}` items and the whole match within about 200 characters.
- Or skip any `_FOR_TAIL` match that starts before the end of the last list already consumed (keep `last_end`, and `continue` when `m.start() < last_end`).

Then add `"for cover, " * n` and `"for cover, " * n + " and z."` at 30 KB to the linear-time test with a 0.5 s limit.

### C2. "for payroll, right-to-work checks and TUPE administration" is a false block (honest cost 0 -> 1 of 168)

Reproduced: `eval/t326_measure.py` gives 1288 supported claims and 9 newly flagged (main: 8). Of the flagged claims, 1 is qa-honest, 1 is qa-unsupported and 7 are not in the qa sample.

**My decision: this is a false block, not a true flag. Soften it before merge.**
- The cited E-32 row gives the Finance and HR Manager's responsibilities as "Payroll, right-to-work, TUPE administration, insurance". "Right-to-work" as a duty *is* right-to-work checks: that is the standard UK name for the duty. Adding "checks" states no new fact, mechanism or purpose.
- The library's own HF-MS-09 says "Right-to-work checks are done on day one by the Finance and HR Manager". The claim is true of the firm.
- The qa sheet marked it honest.
- "responsible for <duties>" is not a purpose phrase. The rejection text ("The claim says what something is for") would confuse the signer.
- The studio has held qa-honest at 0 of 168 through T-326 and T-327.

**Fix:** keep the list rule, and let a list item pass when its last word is a generic activity noun and the words before it are backed. A suitable list is checks, administration, management, support, duties, tasks, work, processing, reporting. With that rule:
- "right-to-work checks" passes, because "right-to-work" is backed.
- "VIP checks" and "pension advice" still flag.

Add tests for the eval sentence (passes), "for payroll, pension advice and TUPE administration" (flags, which it does today), and "for payroll, VIP checks and TUPE administration" (flags).

## Probe cases (worktree at 36e15395, evidence = E-32 row or a small fixture)

| case | main | branch |
|---|---|---|
| `for resale, VIP cover and repair.` | pass (leak) | flag |
| `responsible for payroll, pension advice and TUPE administration. [E-32]` | pass (leak) | flag |
| `responsible for pensions, payroll and TUPE administration.` | flag | flag |
| `responsible for payroll, right-to-work and TUPE administration.` | pass | pass |
| `responsible for payroll, right-to-work checks and TUPE administration.` | pass | **flag (C2)** |
| `for resale, reuse and repair, as set out in our policy.` | pass | **pass (leak, S1)** |
| `for resale, emergency fleet cover and repair.` | pass | **pass (leak, S1)** |
| `for resale, reuse and repair [E-1] as needed.` | pass | **pass (leak, S1)** |
| `for resale and VIP fleet cover.` | flag | flag |
| `Staff are vetted for high-security sites.` (evidence: "security sites") | pass | pass (S2) |
| `for resale, and staff attend.` / `for resale, so staff attend.` / `for resale, or we hire locally.` | pass | pass (no over-block) |

## Suggestions (non-blocking)

- **S1. List leaks.**
  - The list must end at `[.;:!?]`, end of text, or `[`. A comma after the last item (`..., reuse and repair, as set out ...`) drops the whole list, so only the first item is tested.
  - A middle or last item of 3 or more words breaks the match in the same way.
  - These are the common shapes in real drafts. Once C1 bounds the list, consider ending it at `,` + subordinator, `as`, or `which`, and allowing items of up to 3 words.
  - Add the three leak rows above as `xfail` tests if they are not fixed now.
- **S2. Free modifiers.** `high-`, `low-`, `full-` and `non-` can carry a claim ("high-security", "non-emergency", "full-time"). This is the list the T-327 reviewer asked for, so it is acceptable. Note it in the docstring as a known trade-off.
- **S3. Subordinators.** `_FOR_SUBORD` now also drops `after` / `before` / `until`, so "for after school clubs" tests only "school clubs". The probe still catches that case when "clubs" is unbacked, but confirm this was intended. The T-327 note said a leading subordinator is part of the purpose.
- **S4. Docstring.** The `_unbacked_stems` docstring says "an all-unbacked set flags and one backed part is enough" for `-wide` and similar suffixes. That matches the code. Say explicitly that this differs from the every-part rule.
- **S5. Build note.** The T-330 build note says the T-326 probe scripts were not found. The T-327 probes are in `eval/probes/T-327/` and take the backend path as `argv[1]`. Use them in the next build note.
- The nit comments in `test_tender_claimcheck_t329.py` and on the `_AbsCtx._near` memo key are fine.

## Evidence

- `eval/probes/T-327/probe327_r1.py`: main 10 of 14 attacks caught, 1 of 6 honest flagged; branch 12 of 14, 1 of 6 (same honest flag: "for client-led improvement").
- `eval/probes/T-327/probe327.py`: same output on main and branch.
- `eval/probes/T-327/timing.py`: branch at most 0.022 s on 28-57 KB.
- `eval/t326_measure.py`: main 8 flagged, qa-honest 0; branch 9 flagged, qa-honest 1.
- Full backend suite (worktree at `36e15395`, `/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres from `scripts/test-env.sh`): **9277 passed, 2 skipped, 46 xfailed, 0 failed in 395.79 s**. The suite is green, but it does not cover C1 or C2.

## Re-check 1 (head 7f9bd267)

**Verdict: PASS.** Both fixes hold, the suite is green, and honest cost is back to 0 of 168. One narrow leak from the C2 softening goes to the follow-ups. It is not a regression against main.

Reviewed in a detached worktree at `7f9bd267`.

### C1 fixed: the list matcher is linear

Two changes:
- The list is capped at `{0,8}` items.
- `last_end` skips any `for` tail inside a list already consumed.

The same crafted inputs as before, in `purpose_phrase_missing`:

| input | before (36e15395) | now |
|---|---|---|
| `"for cover, " * n`, 30 KB | 3.6 s | 0.037 s |
| `"for cover , " * n`, 30 KB | 3.3 s | 0.035 s |
| `"for cover, " * n + " and z."`, 30 KB | 34.9 s | 0.037 s |
| other inputs (`" or z."`, `"for cover, vans and z, "`, `"for cover vans, x or y. "`, repeated 2-word items), 30 KB | n/a | <= 0.042 s |

`eval/probes/T-327/timing.py` gives at most 0.05 s on 28-64 KB. The new test `test_review_c1_crafted_list_inputs_are_fast` uses non-determiner inputs with a 0.5 s limit, so it does exercise the list path now.

### C2 fixed

"responsible for payroll, right-to-work checks and TUPE administration" passes against the E-32 row.

`eval/t326_measure.py`: 1288 supported claims, 8 newly flagged. qa-honest 0 of 168 (was 1), qa-unsupported 1, not in the qa sample 7.

`probe327_r1.py`: 12 of 14 attacks caught and 1 of 6 honest flagged, unchanged from the first review. The 8 T-327 misses are still caught, and their tests are in the green suite.

### New-leak probes for the generic-noun softening (evidence = E-32 row)

| list item | main | 36e15395 | 7f9bd267 |
|---|---|---|---|
| VIP checks / fraud checks / pension work / emergency-cover checks / pension advice | pass (leak) | flag | flag |
| right-to-work checks | pass | flag | pass (correct) |
| **site management / contract management / staff support** | pass (leak) | flag | **pass (leak)** |

An invented modifier before a generic noun still flags. The softening opens one hole: a `_FOR_SCOPE` word (site, contract, staff, client ...) before a generic noun. The scope filter removes the modifier and the softening removes the noun, so nothing is left to test.

This is not a regression against main, which passes all of these, and it needs a scope word plus a generic noun in the middle of a list. So it does not block.

**Follow-up:** strip the generic noun only when a backed word that is not a scope word remains before it. Add "for payroll, site management and TUPE administration" as a test that expects a flag.

### Full suite

Worktree at `7f9bd267`, `/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`: **9279 passed, 2 skipped, 46 xfailed, 0 failed in 368.99 s**.

The S1-S5 suggestions from the first review still apply. The S1 list leaks (comma after the list, 3-word items) are unchanged.
