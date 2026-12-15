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

## Re-check 1 (head 60b664cd)

**Verdict: CHANGES.** C-1, C-2 and S-1 are fixed with no new leaks, but the C-1 fix creates a serious honest regression on the most common sentence in a tender.

### What is fixed (75 adversarial probes on main and the branch, plus the original probes)
- C-1 is closed. `£5\n\nM. Smith`, `£5\n\nM&S` and `£5  M&S` as evidence no longer back `£5m`. Pre-existing F-5 forms are closed too: `£5 M&S`, `£5\nM&S`, `£5 M. Smith`, `£5\tM&S`, `£5 m&s`, `£5 M & S`, `£5 M.Smith`, `£5 K. Jones`, `£5 M&S`, `£5 Bn. Smith`. All of these exported on main and block on the branch.
- C-2 is closed. `£5m grand k`, `£5m bill bn`, `£5m bill bln`, `£5m grand thousand`, `£5m mi mi bn`, `£5m bill\nbn`, `£5m bill (bn)`, `£5m grands bn` and `£5m mi k` block. So do `£5k grand`, `£5 thousand grand`, `£5k grands` and `£5k (grand)` against `£5,000` or `£5k`. `£5m grand total` and `£5m bill` still export on identical text.
- S-1 is fixed. `(a) £5,000 (b) £6,000` exports on identical text. The new list-marker rule leaks nothing that main blocks: every `(x) £` form that exports on the branch (`£5 (b) £6`, `(b) 2023`, `(b) 6`, `(b)£6`, `[b] £6`, `(B) £6`, `(t) £6`, `- b) £6`, `(b)\n£6`) also exports on main. `£5 (m) £6`, `(bn) £6`, `(bln) £6`, `(mi) £6`, `(b) (c) £6` and `£5 (b).` block.
- **0 branch exports that block on main** across all 75 probes.
- Still pre-existing on both trees (low follow-up): `£5 M- Smith`, `£5 M' shop`, `£5 M/S`, `£5 M+S`, `£5 M@S`, `£5 M, Smith` and `£5 M.  smith` back `£5m`. Only `&` and `. Capital` are refused.

### New critical issue R1-1: a read scale word followed by ". Capital" or "&" makes an honest figure unreadable
`claimcheck.py` `_scale_at`, the new line `if sc.group(0)[:1].isspace() and re.match(r"\s*&|\.\s*[A-Z]", s[sc.end():])`. Combined with the new `(?<=\s)READ_UNIT` branch of `_UNREAD`, this rule fires on **any spaced scale word that ends a sentence**, not only on a single-letter initial.

| claim (`... [E-1].`) | evidence | main | branch |
|---|---|---|---|
| `We hold public liability insurance of £5 million` | `... £5 million. Employers' liability cover is £10 million.` | export | **block** |
| `Public liability cover is £10 million` | `... £10 million. This meets the council requirement.` | export | **block** |
| `Turnover was £5 million` | `Turnover was £5 million. The firm grew.` | export | **block** |
| `Turnover was £5 bn` / `£5 m` | `... £5 bn. The firm grew.` / `£5 m. The ...` | export | **block** |
| `Turnover was £5,000` | `Turnover was £5 thousand. Staff grew.` | export | **block** |
| `Turnover was £5 million` | `Turnover was £5 million & rising.` | export | **block** |

`£5 million` / `£10 million` insurance cover is the single most common figure in council tenders. Evidence quotes routinely run on into the next sentence, so this would block a large share of honest drafts. It fails closed, so no wrong value exports, but the false-block cost is far too high to merge.

**Fix:** apply the initial/name refusal only when the scale word is a **single letter** (`m`/`k`, either case: `£5 M. Smith`, `£5 M&S`, `£5 K. Jones`), never to `million`, `thousand`, `bn`, `billion`, `mn`, `mln` or `mio`. Better still, apply it only to the capital `M`/`K`, so `£5 m. The` stays read. Add identical-text must-export rows for `£5 million. The ...`, `£10 million. Employers' ...`, `£5 bn. The ...` and `£5 thousand. Staff ...`, and keep the must-block rows for `£5 M. Smith` and `£5 M&S`.

### Tests
- t496 + t495 + t493 + t492 + t490c on 60b664cd: **736 passed, 9 warnings, 15.5 s**. Not re-run in full, because I changed no code (the builder reports 15,991 passed, 0 failed).

## Re-check 2 (head 754de8b7)

**Verdict: PASS.** R1-1 is fixed, every C-1 must-block form still blocks, and the commit adds no export that main blocks on a value-mismatched pair.

### The change
`claimcheck.py` `_scale_at` now refuses the initial/name reading only when the scale word is a single letter (`len(w) == 1`). For lowercase `m`/`k`, only a following `&` refuses. For capital `M`/`K`, both `&` and `. Capital` refuse. Scale words (`million`, `thousand`, `bn`, `billion`, `mn`, `mln`, `mio`) are never refused. The 5-line change is correct, and its comment explains both the C-1 case and the R1-1 case.

### (1) R1-1 is fixed: 14/14 honest identical-text probes export on the branch (main 14/14)
`£5 million. Employers' liability cover is £10 million`, `£10 million. This meets it`, `£5 bn. The firm grew`, `£5 thousand. Staff grew` (claim `£5,000`), `£5 million & rising`, `£5 billion. The`, `£5 mn. The`, `£5 mln. The`, `£5 m. The firm`, `£5 k. The firm` (claim `£5k`), `£5 million.\nThe firm`, `£5 million &amp; more`, `£5 bn & rising`, and `£5 M. the end` (lowercase after the full stop, claim `£5m`).

### (2) C-1 must-block: 0/85 export on the branch (main exports 36/85)
These 17 evidence forms were each tested against the claims `£5m`, `£5 million`, `£5,000,000`, `£5k` and `£5,000`: `£5 M. Smith`, `£5 M&S`, `£5 m&s`, `£5 K. Jones`, `£5\nM. Smith`, `£5\nM&S`, `£5\n\nM. Smith`, `£5\n\nM&S`, `£5  M&S`, `£5\tM&S`, `£5 M & S`, `£5 M.Smith`, `£5 k&s`, `£5 K&S`, `£5\r\nM&S`, `£5 M&S stores`, `£5 M. Smith signed`. Every pair blocks.

### (3) No new leak: differential grid on origin/main (dfd3443e), the pre-fix branch (7daa3b5f) and the branch (754de8b7)
- Grid: 4 number forms (`£5`, `£ 5`, `£5.5`, `£50`) x 19 scale spellings (glued, spaced, case variants, `mn`, `mln`, `mio`, `b`) x 15 tails (`. The x`, `. Smith`, `&S`, `&s`, ` & co`, `  & x`, `.\nThe x`, `\n& x`, `. 2023`, `& 5`, ...). All ordered claim/evidence pairs: **1,299,600 pairs**.
- Branch exports 38,030 and main exports 35,359. Of the branch exports, **29,215 are new in this commit** (they blocked on 7daa3b5f). Of those, 11,546 block on main. A value oracle (number plus scale, reading words as scales) finds **0 value-mismatched pairs** among them. They are honest scale-word-plus-tail forms such as `£5m` vs `£5 mn. Smith`, `£5 million&S` and `£5 Million.\nThe x`.
- Single-letter forms in the newly exporting set: none of capital `M`/`K` followed by `. Capital` or `&`, and none of lowercase `m`/`k` followed by `&`. Lowercase `m. Smith` / `k. Smith` now read as scales. That is the accepted trade-off and matches main.
- The whole branch against main has 14,791 branch-export/main-block pairs. The oracle flags 36 of them, and all 36 are oracle artefacts (`£5. The x` parsed as a word after `5.`; both sides are £5). **0 real value-mismatched leaks.**

### Tests
- t496 + t495 + t493 + t492 + t490c on 754de8b7 (`.venv/bin/python -m pytest -o addopts="" -q -p no:randomly -n 8`): **750 passed, 9 warnings in 18.12 s** (736 at re-check 1, plus the 14 new R1-1 rows). The lead is running the full suite separately.

### Remaining (low, unchanged follow-ups, not blocking)
F-6 (`£\n5 bln`), F-7 (`£5 / bln`), F-8 (`£5%` evidence), the other punctuation after a capital initial (`£5 M- Smith`, `£5 M/S`, `£5 M, Smith`, pre-existing on main), S-2 (`£5-million`), and direction words. These should go into the follow-up task as NEXT-T-496.md says.
