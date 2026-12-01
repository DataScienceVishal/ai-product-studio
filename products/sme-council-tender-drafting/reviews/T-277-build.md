# T-277 build (includes T-276)

Branch `p/sme-council-tender-drafting/T-277`, from origin/main. Not merged. Offline, no model calls, no spend. Frontend untouched.

## What changed

- **T-276** (`tests/test_tender_ingest.py`): argv layout is `[python, -I, WORKER, *args]`. The "tender-parse" check now scans `cmd[3:]` only, so a checkout or venv path containing "tender-parse" cannot fail it.
- **T-277.1** (`app/tender/claimcheck.py`): `year round` / `all-year-round` forms in `_COMMIT_CLAUSE`, `_HEAD_COMMIT`, `_VL_CORE` end in `round(?![\w‐‑-])`, so "Year round-up meeting" passes (as on main before T-273). All real forms still block.
- **T-277.2**: new `_post_cite_tail`, called from `_uncovered_clause` before the run logic. After each citation it walks the "(...)" groups and "; ..." segments that follow directly, and blocks on a strong or weak verbless commitment, a commitment word or a label/value pair (same lists T-271b/T-273 use for the tail after ' - ' or ':'). It stops at the first plain word. "(...)" groups use `_VL_STRONG_IN`, so "(10 weeks to go-live)" stays a timeline. Blocks: `[E-1] (service credits).`, `[E-1]; weekend rates.`, `[E-1] (fees: none).`.
- **T-277.3**: every 24/7 pattern (4 literals plus the `24\s*[/-]\s*7` one) gets `(?!\s*[/‐‑-]\s*\d|\s+(?:19|20)\d\d\b)`. I used this instead of the broader `[\s/‐‑-]*\d` so "24/7 365 ..." still matches. Tokenising splits "24-7/2026", hence the year clause. Linear: no nested quantifiers; timing test at n=2000 and 20000.
- Tests: `tests/test_tender_claimcheck_t277.py`, 59 tests (negatives: year round-up headings, honest tails "(see Appendix C)", "; see schedule", two cited sentences in a row, dates; positives: all year-round forms, 24/7 forms, nine tail blocks, timing).

## Branch vs main probe
Script ran `blocking(apply_rules(...))` on 552 drafts: all 495 `[E-` literals found in `tests/test_tender_*.py` plus a 57-draft grid (28 honest and 28 commitment tails, each as "(x)" and "; x", plus a two-cite sentence). Result: **5 differences, all intended** (False -> True): `(service credits)`, `(weekend rates)`, `(fees: none)`, `; service credits`, `; weekend rates`. Zero honest-negative changes. Honest-looking "(see Appendix C)", "(section 3)", "; see schedule" etc. unchanged.

Known remaining behaviour: an honest tail naming a weak noun ("(rates are in Appendix C)") now blocks (fail closed, same as T-273 does after ':').

## Tests
Full backend suite on the final code tree (venv from requirements-dev, local Postgres 16, model keys unset), from `app/backend`: `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests` = **4616 passed, 1 skipped, 8 xfailed, 0 failed** (620 s). Baseline 4557; +59 new. The only commit after this run adds this note. No frontend change, so no vitest/tsc.
