# T-353 build: T-351 reviewer suggestions

Branch `p/sme-council-tender-drafting/T-353` (from main). `trendclaims.py`, T-350/T-354 branches and sealed `eval/probes/T-346` untouched.

## Changed
- S1: `apply_rules_guarded(..., *, kept=None, time_limit_s=..., ...)`: `kept` is keyword-only. Both callers in `check_draft` now pass `kept=kept`. Repo-wide grep (app, tests, eval, reviews scripts): no other caller passes `kept`.
- S2: docstrings of `eval/run_m3.py` and `eval/t340_live.py` say they build main's old flat passage by hand and call `apply_rules` without `kept`, so trend verdicts are not the production (line-kept) form.
- S4: `test_code_scan_still_linear` now does 7 rounds, timing n=4000 and n=8000 back to back, takes the minimum per size, and keeps the 3.0 bound (linear ~2x, quadratic ~4x). Reason in a code comment: contention only adds time, so the minimum is the least noisy estimate and interleaving makes a load burst hit both sizes.
- S5: no code change to the sets. Comment above `_ANY_BREAK` explains why it omits `\x1c-\x1e`; new test `test_any_break_and_rare_sep_neutral` (t351 file) proves `flat_passage(keep_lines(t,cap)) == " ".join(t.split())[:cap]` and no separator survives, over all pairs of 14 separators x 3 shapes x 4 caps. Aligning would have changed `flat_passage` on raw text, so I did not.

## S6 (measure only): separators in stored evidence
Scanned (excluding sealed T-346): `demo-data/` (12 DOCX packs, md/json/csv, raw chars and JSON/XML escapes, DOCX XML parts), `app/backend/fixtures/`, `app/backend/tests/`, `eval/`.
- U+2028: 0, U+2029: 0, U+0085: 0, \x1c-\x1e: 0, \v: 0, \f: 0. File list: none.
- Extractors (`app/tender/parse_worker.py`): `clean()` strips `[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]` (so \v, \f, \x1c-\x1e, \x85 never reach storage) but does NOT strip U+2028/U+2029. python-docx turns `w:br` into `\n` (checked), so DOCX cannot emit U+2028 from soft breaks. `pypdf.extract_text` would only emit U+2028 if a font maps a glyph to it (rare); `parse_txt` keeps it if the uploaded text file has one. Conclusion: the T-351 fallback should almost never fire on DOCX evidence; PDF/TXT unmeasured on real uploads (no real corpus in repo).

## Tests (exact final code tree, app/backend, local Postgres 16 via scripts/test-env.sh, `/usr/bin/python3 -m pytest -n 8 -q -o addopts=""`)
- Full suite: **10682 passed, 25 skipped, 50 xfailed, 0 failed** (550 s). Baseline 10681 + 1 new test.
- `test_tender_claimcheck_t287.py` under `-n 8`, 5 consecutive runs: 5/5 no failures (the file's xfails are existing). Also passed in 3 of 4 runs sharing `-n 8` with t351/t328/t346; the first mixed-run with the old (non-interleaved best-of-5) version failed once, which prompted the interleaved version.
