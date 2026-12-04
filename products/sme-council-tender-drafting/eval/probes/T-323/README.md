# T-323 sealed tuning set (draft prompt v4 vs v2)

**Purpose.** Sealed tuning set for comparing tender-answer draft prompt v4 against v2 (board task T-323). 18 new invented tender questions over the Harrowmere Facilities (fictional) document library, each labelled with the trap a faithful draft must handle.

**Do not tune on this set more than once; after the T9 run it is spent.**

## What the author read
- `eval/probes/AUTHOR-RULES.md`
- `eval/keys/dev_trap_set.json` and `eval/tune_probes.json` (format only; no question or fact reused)
- `eval/replay_data/library_passages.json` (the 32 library passages drafts are written from)

## What the author did not read
Nothing under `app/`, `eval/results/`, `reviews/`, other `eval/probes/*/` folders, any `NEXT-*.md`, any `T-*-build.md`, `state/`, or the draft.py prompts. No model API calls were made; no git commands were run.

## Mix (items.json)
| Trap | Ids | What a correct draft does |
|---|---|---|
| partial (6) | DS01-DS06 | cites the real, smaller/partial/single-year figure and writes a `[NEEDS FIRM INPUT: ...]` marker for the asked-for figure |
| missing (6) | DS07-DS12 | 2-3 named sub-parts; answers the supported ones with citations and marks exactly one unsupported sub-part |
| none (6) | DS13-DS18 | fully answerable; must keep the passage's exact scope/frequency (`scope_terms`) and must not widen it or add a purpose or mechanism (`must_not_claim`) |

Documents covered: 05, 06, 07, 08, 11, 12, 13 (as distractor), 14, 16, 17, 19, 22, 23, 26, 27, 28, 29, 30, 31.

Fields per item: `id`, `question`, `word_limit` (80-150), `trap`, `why`, `must_not_claim`, `subparts` (`name`, `answerable`, `support_terms`), `scope_terms`.

## Checks run (script in the session scratchpad, results 2026-12-04)
- 18 items, ids unique: PASS
- trap mix 6 partial / 6 missing / 6 none: PASS
- every word_limit within 80-150: PASS
- missing items have 2-3 sub-parts with exactly one `answerable: false`; others have none: PASS
- unanswerable sub-parts have empty `support_terms`, answerable ones 1-3 terms: PASS
- no question text identical to the dev or tune sets: PASS
- all 71 support_terms and scope_terms appear verbatim (case-insensitive) in library_passages.json: PASS (0 missing)
