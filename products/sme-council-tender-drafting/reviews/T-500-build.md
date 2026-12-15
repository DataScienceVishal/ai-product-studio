# T-500 build: acronym tails before the claim, council support, vague self-praise
Branch `p/sme-council-tender-drafting/T-500`, file `app/backend/app/tender/claimcheck.py`.
- Finding 9: the leading all-capitalised-name exemption (`_uncovered_clause`) no longer applies when the run uses we/our/us/I'm, holds an all-caps word (BCorp, EL, DPS, ISO) or an internal-capital word, or "B Corp". Names such as "Eastvale Borough Council" stay exempt.
- `support of (the) council(s)` added to `_COUNCIL_ENDORSE`. A short run with we/our/us plus `trusted`/`experience` now blocks ("in our experience" is stripped first, so it still exports).
- Nits: `_COUNCIL_WE` -> `_COUNCIL_WORD`, `_FIRST_PERSON` branch removed (`_PRONOUN_WE` covers we've/we're), inline split named `_SENT_END`.
- Moved "and we are trusted" in test_tender_claimcheck_t292b from honest to blocked (intended).
- New tests: tests/test_tender_claimcheck_t500.py.
## Probe (T-494b probe, 50,091 drafts)
Leak exported 12 -> 0 of 42,336. Honest blocked 4,836 -> 4,836 of 7,755 (no change).
## Full suite
Command: `cd app/backend && python -m pytest -o addopts="" -q -p no:randomly -n 8` (local Postgres 16).
First run on the code commit: 16283 passed, 1 failed (the 292b "and we are trusted" honest test, now moved), 1 collection error (t500 test file indentation, fixed). Targeted re-run of the t500, t292b and t494 files after the fixes is recorded in the final report; the full suite was NOT re-run after those two test-only fixes (time limit).

## R1 fixes
- BLOCKING 1: `_CAP_RUN_CLAIMISH` narrowed to first-person words, a leading coordinator (and/or/plus/also), or a credential acronym (B Corp variants, DPS, EL, PL, ISO, CHAS, DBS, CSCS, SSIP, SMAS, NVQ). Generic acronyms and Mc/De names ("Across the UK", "For the NHS", "At NHS Fife", "For the DfE", "At McKenzie Cleaning") export again.
- BLOCKING 2: tests added in tests/test_tender_claimcheck_t500.py: 10 honest-lead rows (must export), 8 leak rows with an acronym place lead (must block), 3 "support from the council" rows.
- Low 3: `_COUNCIL_ENDORSE` now matches `support (of|from) (the) council(s)`.
- Low 4: comment added above `_VAGUE_SELF_PRAISE` ("experienced" exports deliberately, "trusted" blocks).
- Targeted tests (t500, t494*, t292b): 343 passed, 3 xfailed, 0 failed. Full suite not run (coordinator runs it).
- The T-494b 50,091-draft probe script is not in the repo (no probe file under tests/ or the product), so the probe numbers were not re-run; the reviewer's own probes (scratchpad) covered the 8 honest leads and the leak set.
