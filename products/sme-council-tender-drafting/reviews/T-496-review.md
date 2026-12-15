# T-496 review: claim checker T-495 follow-ups (F-1..F-4)

Branch `p/sme-council-tender-drafting/T-496` @ bcd4fbb6 vs `main` @ 7cb0b3be. Reviewer run 2026-12-15.
Files: `app/backend/app/tender/claimcheck.py` (+23/-12), `tests/test_tender_claimcheck_t496.py` (new, 72 rows), t495 test and build-note housekeeping.

**Verdict: CHANGES** (two new wrong-value exports that block on main; both have small fixes)

## Summary
The F-2/F-3/F-4 work does its job. In my 810,000-pair differential grid (3 numbers x 6 pound prefixes x 45 suffixes, all pairs within the same number, 3 sentence frames, main and branch run side by side), **132,910 pairs that exported on main with a mismatched or unreadable value now block**. Those include `£5 (bln)`, `£5 - bln`, `£ 5 bln`, `£5 -million`, `£5 (grand)` and `£5 —bln` against `£5`. The builder's own 15,714-pair grid passes. Regex performance is fine: 100k-character whitespace and bracket runs time the same on both trees (at most 0.7 s for a whole `apply_rules`, with no super-linear growth).

The bar is "no invented figure that blocks on main may export on the branch", and the branch breaks it in two places.

## Critical issues

### C-1. `_SCALE` `\s*` lets a scale letter from the next paragraph or line scale the figure (wrong value exports)
`claimcheck.py:338`: `_SCALE = re.compile(r"\s*(m|millions?|k|...)\b", re.I)`. `\s*` crosses any number of newlines, and `\b` holds before `&` or `.`. So an evidence `£5` followed by a paragraph that starts with `M.` or `M&S` is read as **£5m**.

| claim | evidence | main | branch |
|---|---|---|---|
| `Insurance £5m [E-1].` | `Insurance £5\n\nM. Smith signed.` | block | **EXPORT** |
| `Turnover £5m [E-1].` | `Turnover £5\n\nM&S stores.` | block | **EXPORT** |
| `Turnover £5m [E-1].` | `Turnover £5  M&S stores.` (2 spaces) | block | **EXPORT** |

This inflates a real figure x1,000,000, and paragraph breaks are normal in extracted PDFs. The single-space and single-newline forms (`£5 M&S`, `£5\nM&S`) already export on main (pre-existing, see F-5). The branch widens the gap to any whitespace run.
**Fix:** read the scale only across horizontal whitespace: `_SCALE = r"[ \t  ]*(...)\b"`, or at most one newline to keep main's behaviour. The unread side (`_UNREAD`/`_STACK`) can keep `\s*`, because it fails closed. Add a regression row: `£5\n\nM. Smith` and `£5  M&S` as evidence must not back `£5m`.

### C-2. F-1 stops the stack scan at bill/grand/mi, so a scale word after them is never seen
`claimcheck.py:385-397` (`_unreadable_end`) with `_UNREAD_STACK_UNIT` (line 352). After a read scale, `_STACK.match(s, sc.end())` no longer matches ` bill`, ` grand` or ` mi`, so the function returns `None` and never looks past that word.

| claim | evidence | main | branch |
|---|---|---|---|
| `Insurance £5m [E-1].` | `Insurance £5m grand k.` | block | **EXPORT** |
| `Turnover £5m [E-1].` | `Turnover £5m bill bn.` | block | **EXPORT** |
| `We hold insurance of £5m bill bln [E-1].` | `... £5m bill bln.` vs `£5m` (q.py frame) | block | **EXPORT** |
| `£5m bill m` / `£5m grand thousand` / `£5m bill bn` | `£5m` | block | **EXPORT** |
| `Turnover £5 thousand grand [E-1].` | `Turnover £5,000.` | block | **EXPORT** |
| `Turnover £5k grand [E-1].` | `Turnover £5,000.` | block | **EXPORT** |

These are unrealistic strings, but they break the fail-closed bar the branch set itself. `5k grand` / `5 thousand grand` also has a plausible reading of £5m (5,000 grand).
**Fix:** when the word after a read scale is bill, grand or mi, skip it and run `_STACK` again from its end (`£5m bill bn` and `£5m grand k` then become unreadable). Also, do not exempt `grand` after `k`/`thousand` (keep it stacking there; `£5m grand total` still exports). Add these rows to `test_f1_invented_still_block`.

## Suggestions (should do in the same round)
- **S-1 honest cost of `(b)`.** The bracket separator together with the unread word `b` makes enumerated schedules block even on identical text: `Rates are (a) £5,000 (b) £6,000` exports on main and **blocks on the branch** (claim and evidence identical). Pricing schedules with `(a)/(b)` labels are common in tender documents. Recommended: in the bracket/dash branch of `_UNREAD`, leave out single-letter list labels (`b`, `m`, `k`) when they are closed by `)` and followed by another figure, or drop `b` from the bracket form only. Re-run the grid to confirm `£5 (b)` vs `£5` still blocks or is judged acceptable.
- **S-2 `£5-million`.** `A £5-million contract` (identical claim and evidence) now blocks. Main exported it, but main also exported `£5` vs `£5-million`, which was a leak, so failing closed is right for now. A low follow-up could read a hyphenated *read* scale (`-million`, `-m`, `-bn`) as the scale, since that is standard UK press style.
- The accepted honest blocks `£5-bill`, `£5 (b)`, `£5-m`, `£5 (m)` are reasonable fail-closed outcomes, apart from the S-1 list-label case.

## Low follow-ups (pre-existing on main, not caused by this branch)
- F-5: `£5 M&S` / `£5\nM&S` / `£5 M. Smith` (one space or newline) already read as £5m on main. C-1's fix should cover this as well (for example require the scale word not to be followed by `&` or `.` plus a capital, or treat a capital `M` followed by `.` as an initial).
- F-6: `£\n5 bln`, `£\r\n5 bln` and `£ \n 5 bln` still export against `£5` on both trees, because `_NUM` allows only `[ \t ]` after the sign, so the figure is bare. F-2 is incomplete for line-wrapped PDFs. Adding `\n` (and ` `) to `_NUM`'s gap is the fix.
- F-7: `£5 / bln` exports against `£5` on both trees (slash separator).
- F-8: `£5%` and (on the branch) `£ 5%` as evidence back a claim `£5`. Malformed input, low.
- Note, not a defect of this branch: the deterministic layer does not check direction words. `over £5m` vs `under £5m`, `saved` vs `lost` and `Profit` vs `Loss` export on main with `£5m`. The branch now treats `£ 5m` the same way, so `over £ 5m` vs `under £5m` changed from block to export. That is parity with the no-space form, not a new class. The model verdict is what covers these.

## Evidence
- Tests on the branch (my venv from requirements-dev.txt + pytest-xdist, local Postgres 16): `pytest -o addopts="" -q -p no:randomly -n 8` over t496, t495, t493, t492, t490c: **708 passed, 9 warnings, 15.4 s**. No code changed, so I did not re-run the full suite. The builder reports 15,963 passed / 73 skipped / 55 xfailed / 0 failed.
- Differential grid (scripts in reviewer scratch, not committed): 810,000 pairs. Main-export → branch-block on value-mismatched pairs: 132,910. Branch-export → main-block flagged by my crude value oracle: 8,793. I triaged these by category: nearly all are honest (Grand Prix, `£ 5m` = `£5m`, read-scale-then-bill/grand/mi, bare `5 million` = `£5m`). The real leaks are C-1 and C-2 above, which I confirmed by hand probes on both trees.
- Hand probes: 106 + 25 + 21 + 8 pairs run on both trees. Results are quoted in the tables above.
- Performance: `£`+100k spaces 0.14 s; `"£ "`x100k 0.71 s (main 0.69); `("5"+100k spaces)x3` 0.45 s (main 0.41); `("5 ("+50 spaces)` repeated to 100k 0.17 s (main 0.16).
