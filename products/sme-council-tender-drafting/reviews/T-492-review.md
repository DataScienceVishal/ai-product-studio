# Review: p/sme-council-tender-drafting/T-492 (6cedffb0)

Reviewer: reviewer agent, 2026-12-15. Diff: `git diff main...p/sme-council-tender-drafting/T-492` (3 files: claimcheck.py lines 337-338, tests/test_tender_claimcheck_t492.py, T-492-bughunt.md).

## Verdict: PASS (with one follow-up bug to file)

## Summary
The change adds `thousand` (x1,000) to `_SCALE` / `_SCALES`. `_scale_at` still applies any scale word only to a pound figure, and for bare numbers only `million|billion|bn|attached k`, so `thousand` scales `£` figures only. B-492-1 is closed in both directions. No bare number is scaled, so T-361 C5h is safe. The fix moves one existing class of invented-figure export (stacked scale words, "£250 thousand million") rather than opening a new one. It should be a follow-up, not a blocker (see C-1).

## Evidence

### Tests (worktree, scratchpad venv)
- `tests/test_tender_claimcheck_t492.py`: **18 passed in 2.39s**
- `tests/test_tender_planclaims_t361.py` (holds C5h, "640 thousand litres"): **121 passed**
- `pytest tests -k claimcheck -q`: **exit 0**, about 11,680 passed, plus the existing xfail and skip markers. No F and no E in the output (`scratchpad/t492_claimcheck.out`).

### Probe: `claimcheck.apply_rules`, main (5bc8e689) vs branch
Template: claim "We hold insurance of X [E-1].", evidence and quote "We hold insurance of Y." Script: `scratchpad/probe492.py`, `probe492b.py`.

| claim | evidence | main | branch | note |
|---|---|---|---|---|
| £250 thousand | £250 MM / mm / millions / mil | EXPORT | block | B-492-1 closed |
| £250 mm / millions / mil | £250 thousand | EXPORT | block | reverse closed |
| £250 MM | £250 thousand | block | block | |
| £250 thousand | £250 (bare) | EXPORT | block | another invented export closed |
| £250 | £250 thousand | EXPORT | block | closed |
| £250 thousand | £250 thousands | EXPORT | block | honest false block (acceptable) |
| £1.5 thousand | £1,500 | block | EXPORT | correct, same value |
| £1.5 thousand | £1.5 | EXPORT | block | closed |
| £1.5 thousand | £1.5m / £1,500,000 / £15,000 | block | block | |
| £250 thousand | £250,000 / £250k | block | EXPORT | correct, same value |
| 250 thousand (no £) | £250 | EXPORT | EXPORT | existing: bare figure unscaled by design (C5h) |
| 250 thousand | 250,000 / £250,000 | block | block | bare not scaled, unchanged |
| £250 thousand | 250,000 / 250 thousand (no £) | block | block | a £ claim still needs a £ source |
| 640 thousand litres | 640 thousand litres / 640 litres | EXPORT | EXPORT | C5h unchanged |
| 640 thousand litres | 640,000 litres | block | block | unchanged |
| £250 thousands | £250 MM / £250 | EXPORT | EXPORT | existing B-492-3 class ("thousands" fails `\b`) |
| £250 thousandth | £250 | EXPORT | EXPORT | existing, unread word |
| **£250 thousand million** | **£250,000 / £250k** | block | **EXPORT** | **C-1** |
| £250 thousand million | £250 | EXPORT | block | |
| £250 thousand billion / bn / m / k | £250,000 / £250k | block | EXPORT | C-1 |
| £250k million | £250k / £250,000 | EXPORT | EXPORT | existing on main, same class |
| £2 million million | £2m / £2,000,000 | EXPORT | EXPORT | existing on main, same class |

Role and year cases (claim figure present in the source in another role or year):

| claim | source | main | branch |
|---|---|---|---|
| Our insurance is £250 thousand | Our turnover is £250,000 and insurance is £5m. | block | EXPORT |
| Our insurance is £250 thousand | Our insurance is £5m; in 2019 it was £250,000. | block | EXPORT |
| Our insurance is £250k | (same two sources) | EXPORT | EXPORT |
| In 2024 our turnover was £250 thousand | In 2023 ... £250,000. In 2024 it was £400,000. | block | block |

The role and year exports for "thousand" are the existing role gap that "£250k" already has on main. "thousand" is now read like "k", so it inherits the same gap. On main the "thousand" spelling was blocked only because the number was misread. This is not a regression in the fix's logic.

## Critical issues
None that block the merge.

## Issues to file (follow-up, ranked)
- **C-1 (medium, existing class, more reachable now): stacked scale words read only the first word.** `claimcheck.py:350` (`_scale_at` uses `_SCALE.match` once). "£250 thousand million" (British usage for £250bn) is read as £250,000 and is backed by "£250,000" or "£250k". On main the same claim was backed by "£250", and "£250k million" or "£2 million million" export on main too, so the hole is not new. Since "thousand million" is a real idiom, it is more likely to appear now. Fix: in `_scale_at`, if another scale word follows the matched one (`\s*(thousand|million|billion|bn|mn|mln|mio|m|k)\b`), return a value that cannot match (fail closed). Do the same in `_UNIT_ALT` for the extra-figure check. Add the table rows above as tests.
- **C-2 (low, existing):** the support side does not check role or year, so a figure in another role backs the claim ("insurance £250k" backed by "turnover £250,000"). It applies to every spelling, not only this change. It belongs with the extra-figure and role work, not this branch.
- **C-3 (low, existing, B-492-3):** "thousands" and "thousandth" are unread, so "£250 thousands" can be backed by "£250 MM". Folding in "fail closed on any unknown unit word right after a pound figure" would close this too.

## Suggestions
- Extend `test_tender_claimcheck_t492.py` with the bare-number guard ("250 thousand" vs "250,000" blocks; "640 thousand litres" vs "640,000 litres" blocks), "£1.5 thousand" vs "£1,500" exports and vs "£1.5" blocks, and "£250 thousand" vs bare "£250" blocks. These lock in this behaviour.
- The comment on line 338 is good. It records why bare figures are excluded.

## Checklist
- Correctness: B-492-1 closed both ways. Decimal arithmetic is exact (£1.5 thousand = 1500). Case-insensitive via `unit_key`.
- Security, performance: no new surface. One alternation added to a regex that already exists, no cost change.
- Maintainability: a minimal change with a focused test file.
