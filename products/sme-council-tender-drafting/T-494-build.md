# T-494 slice 1: cred-clause leaks and honest recoveries

Branch `p/sme-council-tender-drafting/T-494`. Code: `app/backend/app/tender/claimcheck.py` (`_CRED_CLAUSE`, new `_POSSESS`, `_SCAFFOLD_PHRASES`, `_cred_clause`). Tests: `app/backend/tests/test_tender_claimcheck_t494.py` (53 rows). The allowlist redesign is NOT done (later slice).

## What changed
1. `_CRED_CLAUSE` gains: `(re|pre)?assessed`, appraised, evaluated, benchmarked, scored, monitored, reviewed, `bcorp`, `b corporation`, `short-?listed`, case-sensitive `EL` and `DPS`, `on (the) register|roster`. Fold-text match kept.
2. `_POSSESS`: have/has/had/run/runs/lease/leases/leased, then at most two adverbs (`-ly`, also, always, now, still, just, even), then a/an/our/own/digits/two..twelve, then a noun. Narrow by design: no participle allowed between (so "as we have set out a plan" is not matched by it), and the nouns look, say, word, moment, chance, chat, think, view, duty, plan are excluded.
3. `_SCAFFOLD_PHRASES` (exact, case-insensitive, any whitespace): as listed below/above, listed above, passed to us / the council, where permitted, as permitted, as time permits, where the weather permits, tried and tested, under the framework, this framework. Removed (replaced by a space) from the run, raw and folded separately, before `_CRED_CLAUSE` and `_POSSESS` are applied.

## Tests
- t494: 53 rows: 17 assessment/list leaks, 9 possession, 9 guards (credential word elsewhere in a run with a scaffold phrase still blocks), 8 honest scaffolding, 12 recoveries.
- t494 + t292b + t278: 176 passed, 3 xfailed (the 3 t292b strict xfails still xfail, none became XPASS, so none converted).
- FULL `pytest -o addopts="" -q -p no:randomly -n 8 tests` from app/backend on the branch tree (venv /opt/venv494, local Postgres 16): **16073 passed, 73 skipped, 55 xfailed, 0 failed** (372 s).

## Measurement (main vs branch; draft `We hold ISO 9001 [E-1] <tail>.`; harness not committed)
- Must-block tails (35: 17 leaks, 9 possession, 9 guards): main blocks 13, branch blocks 35. 22 export->block, all intended.
- Must-export (20: 8 honest scaffolding + 12 recoveries): main blocked 13, branch blocks 0. 13 block->export (all the listed recoveries; "as  listed\nbelow" included).
- Previously-blocked invented tails: t292b LEAKS + LEAKS_R1 (54): 54 blocked on main, 54 on branch. block->export of any invented tail: 0.
- Honest tails (161 generated adjectives and scaffolding, 13 t292b honest, 46 t278 literals): block count identical on both trees (14 / 0 / 18), export->block 0, block->export 0 (the 14 and 18 blocked are same-on-both, mostly non-tail literals and words like own/hold already on main).

## Decisions
- Possession matcher excludes participle gaps (narrower than "0-2 words") to keep "as we have set out ..." style text exporting.
- `EL`/`DPS` are case-sensitive so ordinary lowercase "el" is untouched.
- Scaffold phrases are removed per text variant, so a homoglyph-hidden credential still blocks via the fold pass; a homoglyph-spelled scaffold phrase simply does not recover on the raw pass but does on the folded pass only if no raw hit (raw hit still blocks: raw is checked on its own).

## Risks for the reviewer
- New honest false blocks: bare `have/run/lease + a/an/our/own/number + noun` ("and we have a policy", "and we have an agreed approach" in short tails), `reviewed`, `monitored`, `scored`, `evaluated` ("as reviewed", "regularly monitored"), `DPS`/`EL` mentions. Fail closed.
- `a/an` followed by any non-excluded noun is wide; if honest-rate suffers, extend the noun exclusion list.
- Residual leaks outside this slice remain (misspellings, hyphen splits, other possession verbs such as "own" is already covered, "operate" covered).
