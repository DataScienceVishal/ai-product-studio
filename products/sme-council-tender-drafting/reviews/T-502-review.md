# T-502 review: lead leftovers (possession, superlative, El Corte Ingles, F-C probes)

Branch `p/sme-council-tender-drafting/T-502`, HEAD `5040e5ef`, compared with main at `254f00df`. The merge base is `a8d34760`, and main has not touched `products/sme-council-tender-drafting` since then.

**Verdict: PASS**

## Summary
The four items are done as the build note says. `Their DWP sites,`, `DWP-owned sites,`, `At Leeds-owned sites,` and `Leeds's Biggest premises,` now block, with `We` and with `we`. The superlative check uses a fixed list, so `Budapest`, `Everest`, `Ernest Bevin`, `Premier Inn` and `Mine Rescue` still export. The pronoun match is case-aware (lower case, Title case, and all-caps THEIR/YOUR), and the `owned-`/`managed-` prefix form is gone. All three of my earlier notes are folded in. **No lead blocks on main and exports on the branch** (checked on 82 leak leads), so main gets strictly safer. There are two small coverage gaps in the new rule, F1 and F2 below. Both also export on main and both are low risk: they describe a third party's site and say nothing the bidder holds. They are follow-ups, not blockers.

## Evidence
- Targeted tests (t500, t501, t502, probe_t502, t494) with the venv at `/tmp/claude-0/venv-t502`, run in a separate worktree: **390 passed, 4 xfailed, 1 skipped, 0 failed**. The skip is the gated full probe. Wall time was about 50 s, almost all of it DB fixture teardown. The two fast probe tests take **0.76 s** (lead probe) and under 0.4 s (tail slice: 1 claim x 3 shapes x 95 leak tails = 285 drafts).
- `PROBE_FULL=1`: `test_tail_probe_full_no_leak` **PASSED in 55.3 s** (`leak_exported=0`) on `5040e5ef`. This fills the gap the build note admits: the full tail probe had not been re-run after the switch to a fixed superlative list.
- The T-494b probe claim is true. `eval/probes/T-494b/probe.py` is on main (commits `d33cd294`, `3fe80232`) and the branch contains it. It has 3 claims, 6 shapes, 2,352 leak tails and 464 honest tails.
- Lead probe numbers reproduced. On main: `honest_blocked 24/398, leak_exported 18/92`. On the branch: `honest_blocked 24, leak_exported 0`. All 24 honest blocks on the branch are `Like <org>,`, the same as on main.
- The tests are meaningful. I ran the new t502 test files against a `git archive` copy of main (with `--noconftest`): **18 failed, 25 passed**. 16 of the 20 LEAK rows fail on main, plus `test_superlative_list_is_fixed` and the lead-probe test. The 4 LEAK rows that pass on main (`His`, `Your`, `Best`, `Leading`) already block there through other rules. The HONEST and El Corte Ingles rows pass on both, as expected, since they guard against over-blocking.
- Item 3 (El Corte Ingles): confirmed not reproducible. It exports when the evidence names it, with or without the accent, and blocks when the evidence does not.
- Fresh probe: `reviews/T-502-review-probe.py`, 82 leak leads and 66 honest leads, run on main and on the branch. The evidence names the lead text itself, so any block comes from the lead rule and not from a missing name.

## Critical issues
None.

## Follow-ups (low; each also exports on main; not blockers)

### F1. The hyphen-suffix match is case-sensitive (`app/tender/claimcheck.py:5122`, `_LEAD_POSSESS`)
The pronoun half of the regex is case-aware. The suffix half `[-‐‑](?:owned|leased|...)` is lower case only, so a Title-case version of the item-1 shape still exports:
```
At DWP-Owned sites,   DWP-Owned sites,   At DWP-OWNED sites,   At DWP-Leased premises,   At NHS-Run sites,   At Council-Run sites,
```
Fix: make the suffix group case-insensitive, `[-‐‑](?i:owned|leased|...)\b`. Add `DWP-Owned sites,` to LEAKS.

### F2. A hyphenated superlative compound slips past `_superlative` (`claimcheck.py:5129-5130`)
`_superlative` removes non-letters before the lookup, so `Biggest-Ever` becomes `biggestever`, which is not in the list:
```
At Leeds's Biggest-Ever sites,   At Leeds's Largest-Ever,   At Leeds's Largest‐ever sites,
```
(`Best-Ever` and `Best-Known` already block through another rule.) Fix: split on `[-‐‑]` and test each part, e.g. `any(re.sub(r"[^a-z]", "", p) in _SUPERLATIVES for p in re.split(r"[-‐‑]", w.casefold()))`. Add one row.

### F3. Other gaps the fixed lists leave open (accepted unless they turn up in real drafts)
- Possession participles not in the list: `-occupied`, `-let`, `-tenanted`, `-maintained`, `-staffed`, `-led`, `-contracted`.
- No-hyphen form: `At DWP Owned sites,`, `At DWP Leased sites,`, `At Leeds's Own,`.
- All-caps pronouns not in the list: `At MY Leeds office,`, `At HER Leeds office,`, `At OURS Leeds,`. (`ITS`/`HIS` block through another rule.)
- Ranking words left out on purpose: `Top`, `Premier`, `Prime`, `Flagship sites`, `Most Important,`.
- T-501 S2 is still open: a quantifier lead with no location noun exports (`At Each DWP,`, `At All DWP,`, `At Both DWP,`).

Unicode dashes are covered. En dash, em dash, figure dash, minus, small and full-width hyphen-minus, and soft hyphen all block on main already. U+2010 and U+2011 are handled by the new regex.

## Honest false blocks (new on the branch; all fail closed)
These exported on main and block on the branch:
- **Real organisation names:** `At Your Housing Group,` and `For Your Homes Newcastle,` (social housing, which is this product's market), `At My Time Active,` (a council leisure trust), `At Greatest Hits Radio,`, `At Tesco Finest,`, `At Theirs Ltd,`, `At Highest Point,`, `At Oldest Inn,`, `At Brightest Minds,`.
- **Non-possession descriptors in the suffix list:** `For Leeds-based Acme Group,`, `At Council-funded schools,`, `At NHS-funded sites,`, `At Lottery-funded sites,`, `At Council-run sites,`.

Suggestion S1: drop `based`, `backed` and `funded` from the suffix list. They describe location or funding, not ownership. `Leeds-based` in particular is a common honest lead, so leaving it in costs the most. Consider `run` too. The build note's statement that `At Best Western,` "now blocks" is inaccurate: it, `Best Start` and `Leading Lives` already block on main.

No false blocks on: `Budapest`, `Everest`, `Ernest Bevin College`, `Premier Inn`, `Mine Rescue`, `Westminster`, `Forest Green`, `Everton`, `Holderness`, `Myton Park`, `Hersham`, `Herne Bay`, `Hisingen`, `Ourston`, `Bestway`, `Rolls-Royce`, `Stoke-on-Trent`, `Newcastle-under-Lyme`, `Short-Run Press`, `Hebden-Held Farm`, `HM Prison Leeds`. Pre-existing on main (not T-502): `His/Her Majesty's ... Service` and `At St Mary's,` block.

## Suggestions (maintainability)
- S2: `test_pronoun_acronym_lead_exports` and `test_allcaps_pronoun_lead_pinned` in `tests/test_tender_claimcheck_t502.py` (lines 49-58) are the same test twice. Keep one.
- S3: `_EV[1] += " Budapest. ..."` (line 23) repeats names already in `_EV` and mutates a module global after use. Fold it into the `_EV` literal.
- S4: the tail-probe slice checks only leak tails. One honest slice (`tp.HONEST[::25]` must not block) would also catch an over-blocking change cheaply.

Merge after the coordinator's full suite is green.
