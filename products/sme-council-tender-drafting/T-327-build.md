# T-327 build: purpose_phrase_missing follow-ups (T-326 review Re-check 1 and 2)

Branch `p/sme-council-tender-drafting/T-327` (from origin/main). Code: `app/backend/app/tender/claimcheck.py` (`_FOR_TAIL`, `_TO_VERB`, `_FOR_QUANT`, `_FOR_CUT`, `_unbacked_stems`, `purpose_phrase_missing`). Tests: `app/backend/tests/test_tender_claimcheck_t326.py`. Measure: `eval/t326_measure.py`. Scope widening (rows 5, 26, 48, 49, 96, 97) untouched. Offline, no model calls.

## What changed
1. `to <verb>` checks the whole 60-char clause (the split at the first comma or "and" is gone). Window is still bounded, so still linear.
2. `for` tails take up to 7 words (was 3). `for the purpose(s) of <tail>` is checked on the tail. `monitor` added to the `to <verb>` list. The 3 strict xfails are now plain passing tests (renamed `test_former_known_gaps_now_flagged`).
   - Needed to keep honest rows honest: a long tail is cut at the first verb or subordinator (`_FOR_CUT`: are, will, before, when, which ...), because the first longer-tail run newly flagged "toolbox talks for grounds crews are held every Monday" and "for nesting before work proceeds".
3. Hyphens: the tokenizer (`match_tokens`) already split "short-notice" into short + notice, so splitting alone changed nothing. The real cause of that flag was "short" being in no passage. New rule in `_unbacked_stems`: a hyphenated compound counts as backed when any one part is backed ("short-notice" with "notice" in the passage). Non-hyphenated words still need every stem. Risk: "cost-saving" passes if "cost" or "saving" is in the passage (compound with no part present still flags; tested).
4. `_FOR_QUANT` no longer holds time words (decades years months weeks days hours); `_FOR_TIME` has them. Test asserts the sets are disjoint and durations still skip.
5. `eval/t326_measure.py` now also reports counts of qa-judged honest (L3/L4 E2 qa sheets, `supported_yes_no == yes`) vs qa-unsupported vs not-in-qa-sample among the flagged rows, and how many such rows exist in total.

## Measurements (`/usr/bin/python3 eval/t326_measure.py`)
| | before (origin/main) | after |
|---|---|---|
| supported claims | 1288 | 1288 |
| newly flagged | 8 | 8 |
| qa-honest among flagged | n/a | 0 (of 168 qa-honest supported claims in the L3/L4 E2 sheets) |
| qa-unsupported among flagged | n/a | 1 ("for operational cover") |
| not in qa sample | n/a | 7 |

The set changed by one: "for short-notice cover" is no longer flagged (item 3); "for inclusion in the monthly performance report" (L3, E-29, a 6-word tail, "inclusion" in no passage) is newly flagged and is a near-paraphrase of "captured for the monthly report", so a probable honest flag. Net 8 and 8; one honest-ish flag swapped. Same remaining 7: for cover, for cleaning tasks, for immediate contact, for sickness and leave, for operational cover, to review performance, for client inspection. Note: "to review performance" shows as not-in-qa-sample because the match is on exact claim text; the T-326 review recorded it as a qa-confirmed added purpose.
Intermediate runs: 4+ word tails alone gave 11 (3 new honest-looking, fixed by `_FOR_CUT` and the compound rule).

## Leaks
Probe scripts probe.py and probe2.py of the T-326 review were scratchpad-only and are not in the repo, so I could not rerun them. Instead the T-326 test grids (honest rows, attack rows, bypass rows of Re-check 1) all pass, and the 3 former xfail rows plus the 3 clause-stop attack rows and "for peace of mind for clients" are now flagged (new tests, `test_t327_whole_clause_and_long_tails_flag`). No previously flagged test row stopped flagging. Honest checks: `test_t327_backed_clauses_still_pass`.

## Timing
`test_t327_adversarial_30kb_is_linear`: 6 adversarial inputs of 25 to 30 KB ("for " x7500, "for " + words, a-b- hyphen chain, "to review " x3000, "to track" + comma chain, mixed), best of three, each under 1.0 s, plus a 40x ratio check with a generous bound. Actual times: 0.001 to 0.015 s.

## Suite
Full product suite on the final code tree (`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -rfEsxX`, Postgres from `scripts/test-env.sh`): **9188 passed, 2 skipped, 46 xfailed, 0 failed** (9236 tests; counted from the progress lines because the repo's quiet config drops the summary line). Skips: tests/test_spa.py:166 (frontend not built), tests/test_tender_l4.py:120 (pre-existing). The 46 xfails are all pre-existing markers in other files (t293g, t294 ...); the 3 T-326 strict xfails are gone.
An earlier full run found 2 failures I caused: my helper name `_WORDISH` shadowed an existing module-level `_WORDISH` (broke `quote_big_enough` and the t321 duplicate-name test). Renamed to `_PPM_WORD`; the full run above is after the fix. The only change after that run is this note file.

## Follow-ups
- "for inclusion in ..." could get a synonym entry (inclusion/included) if the signer sees it; not done to avoid tuning to one row.
- Compound rule "any part backed" is lenient; tighten if a real leak shows.
- Repo copies of the T-326 probe scripts would make leak checks reproducible (commit probe.py and probe2.py under eval/probes).
- Scope widening rows remain out of scope.

## Review round 1 fixes (T-327-review.md CHANGES)
- Hyphen rule: a compound is backed only through its head (last part). Suffixes -wide, -based, -led, -related, -specific, -level need an earlier part backed instead. "short-notice" still passes via "notice"; "cost-saving", "client-retention", "staff-wellbeing", "site-safeguarding", "to track site-theft" flag.
- `_FOR_CUT` applies only at index >= 1, so a leading subordinator or noun-like word ("for when emergencies arise", "for after school clubs", "for where flooding occurs", "for once contracts start", "for can recycling") is tested. Docstring updated.
- 11 new test cases (leak rows plus head/suffix pass rows).
- `eval/probes/T-327/probe327.py`: all 22 attacks flagged; honest flags 2 of 17 ("outside the nesting season", "complaint trends and the root causes", both noted by the reviewer).
- `eval/t326_measure.py`: 8 newly flagged of 1288, unchanged.
- Full suite on the final tree: 9199 passed, 2 skipped, 46 xfailed, 0 failed.
