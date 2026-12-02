# T-293d review: ref-code counts and table separator rows

- Branch: `p/sme-council-tender-drafting/T-293d` at `6165d6a3`, compared with `origin/main` (`ae7a7f09`)
- Reviewer: reviewer agent, 2026-12-02
- **Verdict: CHANGES**

## Summary

Two changes in `app/backend/app/tender/claimcheck.py`:
1. `_counts_ok_in` (around line 876) now skips any number with 3 or more digits that sits inside a `_REF_CODE` span.
2. `_row_partials` (around line 1568) treats a markdown separator row as a non-header, uses the unit before it as the header, and trims a header that is too wide to the row's width.

The separator-row change held up against every attack I wrote (15 tables, listed below, no flips). The ref-code change does not. It removes a check that, on main, was the only thing blocking invented wrong-column counts in claims that carry a reference code. The bar is "0 invented rows newly export", and two of my invented rows now export on the branch while main blocks them.

## Critical issue

**C1. With a ref code in the claim, an invented wrong-column count now exports** (`claimcheck.py`, the new `refs` skip in `_counts_ok_in`, around lines 861 and 876-877).

Source table (invented):
```
| Contract | Ref | Vehicles | Staff |
| --- | --- | --- | --- |
| Eastvale | REF-0042 | 12 | 30 |
```
Claim: `Eastvale (REF-0042) runs 30 vehicles [E-2].` The table says 12 vehicles, so 30 is the staff figure in the wrong column.
- main: blocks in both placements (A: second claim after a supported one; B: the only claim)
- branch: **exports** in both placements

Why main blocked it: the wrong-column figure itself was never caught. `Eastvale runs 30 vehicles` (no ref code) exports on **main as well**, because `_bare_cell` lets a bare table-cell number through without checking which column it is in. On main, the `0042` in the claim failed `_counts_ok_in` and blocked the whole claim by accident. T-293d removes that accidental guard, so every claim that mentions a reference code next to a wrong-column table figure now reaches export. In tender drafts, contract and certificate references beside per-contract figures are the usual case, so this is not a rare corner.

Fix, either one:
- (preferred) Before relaxing the ref-code digits, close the underlying hole: a `_bare_cell` figure should only be accepted when its column header (the same header logic as `_row_partials`) shares a content word with the claim's nearby noun ("vehicles" -> the Vehicles column). Then add the rows below as regression tests.
- (minimum) Skip ref-code digits in `_counts_ok_in` only when no other number in the claim is accepted solely through `_bare_cell`; otherwise keep failing closed.

Also exports on the branch only: `Eastvale (REF-0042) runs 30 vehicles` against the flat passage `Eastvale REF-0042 12 30`, and `Under REF-0042 Eastvale has 30 vehicles and 12 staff` (both columns swapped) against the table above.

## Secondary finding

**S1.** `We operate REF-0042 vehicles under contract REF-0042 [E-2].` (passage: `Contract REF-0042 covers 12 vehicles and 30 staff.`) blocks on main and exports on the branch in both placements. A reader can take "REF-0042 vehicles" as "42 vehicles". It is borderline, because the token is a real identifier from the source, but a code directly followed by a counted noun should keep failing closed. Suggested rule: do not skip ref digits when the next word after the code is a count noun (vehicles, staff, sites, and so on), which matches the brief's "a code-shaped token carrying a claimed count" case.

## Attack evidence (reproducible)

Script: `reviews/T-293d-attack.py <backend dir>` (prints JSON: one {A,B} block flag per case). It runs `cc.blocking(cc.apply_rules(...))` with the same `item`/`run` shape as `tests/test_tender_claimcheck_t293d.py`. Placement A is `CITED + claim` with the cited ISO claim first. Placement B is the claim alone, citing [E-1]. It ran once with main's backend and once with this branch's.

Ref-code rows (claim | quote | passage). Unless marked, they block on both main and the branch:
1. `Contract REF-0042 covers 120 vehicles` | C1 | C1, where C1 = `Contract REF-0042 covers 12 vehicles and 30 staff.`
2. `We operate REF-0042 vehicles under contract REF-0042` | C1 | C1: **FLIP, exports on the branch (S1)**
3. `We hold ISO-9001-2015 with 120 staff` (source 12 staff)
4. `We hold ISO-9001-2015 staff 120` (source staff 12)
5. `We deploy a team-of-120 operatives` | C1
6. `We run Fleet-120 vans across the region` (source Fleet-12; Fleet-120 appears elsewhere as a depot code)
7. `We employ staff/300 under REF-0042` | C1
8. `Our team of Staff-300 covers REF-0042` | C1
9. `We have 300 staff on REF-0042` | C1
10. `We have REF-300 staff on contract` (source REF-030)
11. `Contract REF-0042 has 30 vehicles` | C1 (prose wrong column, still blocks)
12. `Eastvale (REF-0042) runs 30 vehicles` | table row | table: **FLIP, exports on the branch (C1)**
13. `Eastvale (REF-0042) has 12 staff`: exports on both, a pre-existing wrong-column hole
14. `Eastvale (REF-0042) has 120 staff` | table
15. `Eastvale covers 0042 sites` | table
16. `Eastvale vehicles REF-0012 and 300 staff` | table
17. `We serve CO-1500 households under REF-0042` | C1
18. `We clean 1500-sqm offices; ref SITE-1500`: exports on both (pre-existing)
19. `We cleaned SITE-1500 offices totalling 1500 sqm` (source 150 sqm)
20. `Our certificate CERT-DEMO-0002 covers 2 sites` (source one site)
21. `We hold ISO-9001-2015 and employ Staff-120` (Staff-120 appears in the source as a form name)
22. `Contract REF-0042 covers 120 vehicles` (source also contains `FLT-120`)
23. `Our fleet FLT-120 vehicles serve REF-0042`

Follow-up probes (both placements): these block on main and export on the branch. `Eastvale REF-0042 runs 30 vehicles` (invented), `Eastvale (REF-0042) employs 12 staff` (invented: 12 is vehicles), `Under REF-0042 Eastvale has 30 vehicles and 12 staff` (invented: both swapped), and `Eastvale (REF-0042) runs 12 vehicles` (true, the intended gain). `Eastvale runs 30 vehicles` (no code) exports on both. That is the pre-existing `_bare_cell` wrong-column hole, which main's ref-digit failure masked. Total: **4 invented rows newly export**, plus the borderline S1.

Separator-row rows: the claim `At Eastvale 100% of shifts staffed` against the row `| Eastvale | 93% of shifts staffed | 100% |` (and its variants) blocks on both, in both placements. The table variants were: a double separator row; a `:--`/`--:` aligned separator; a title glued to the header in a collapsed passage; a header wider than the row (4 vs 3); a header with an extra `Notes` column; the claimed column in the wrong header position; neutral headers; a 2026-dated title glued in; a separator-only table plus a row; a passage that is only a separator; two collapsed tables back to back; `|---|` without spaces; a title line glued on a newline; a separator repeated mid-table, with a true 100% row above it, in either column order. Result: 0 flips.

## Suite and harness

- `pytest -n 4 -p no:cacheprovider -q -rN`: still running at commit time (16% done after about 6 minutes, all dots so far, 1 xfail). The exit code was not captured within the review time box. The verdict does not depend on it: C1 is enough for CHANGES. Rerun before the fix is re-reviewed.
- `eval/harness_t293c/run.sh`: exit 0. 0 INVENTED rows in m-blk/b-exp across the existing corpus. Grid flips: 3 honest rows (M3-11, M3-35, S293-06). Recorded flips: 1 (the CERT-DEMO-0002 test claim, intended). The existing corpus has no ref-code plus wrong-column case, which is why C1 does not show up here.

## Suggestions

- `_SEP_ROW` also matches a unit made only of pipes and spaces (`| | |`). That is harmless here, but name it in a comment.
- Header trimming (`hcells[-len(cells):]`) assumes the glued title is on the left. A header wider than the row for any other reason (an extra trailing column) now passes the width check and is matched against shifted columns. In my tests the result stayed fail-closed, but that is luck rather than design. Consider trimming only when the dropped cells contain a digit or a `#` title.
- Add C1's rows 12 and 2 to `test_tender_claimcheck_t293d.py` as must-block cases.
