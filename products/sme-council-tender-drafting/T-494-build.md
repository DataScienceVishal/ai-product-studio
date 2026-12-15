# T-494 slice 1: cred-clause leaks and honest recoveries

Branch `p/sme-council-tender-drafting/T-494`. Code: `app/backend/app/tender/claimcheck.py` (`_CRED_CLAUSE`, new `_POSSESS`, `_SCAFFOLD_PHRASES`, `_cred_clause`). Tests: `app/backend/tests/test_tender_claimcheck_t494.py` (53 rows). The allowlist redesign is NOT done (later slice).

## What changed
1. `_CRED_CLAUSE` gains: `(re|pre)?assessed`, appraised, evaluated, benchmarked, scored, monitored, reviewed, `bcorp`, `b corporation`, `short-?listed`, case-sensitive `EL` and `DPS`, `on (the) register|roster`. Fold-text match kept.
2. `_POSSESS`: have/has/had/run/runs/lease/leases/leased, then at most two adverbs (`-ly`, also, always, now, still, just, even), then a/an/our/own/digits/two..twelve, then a noun. Narrow by design: no participle allowed between (so "as we have set out a plan" is not matched by it), and the nouns look, say, word, moment, chance, chat, think, view, duty, plan are excluded.
3. `_SCAFFOLD_PHRASES` (exact, case-insensitive, any whitespace): as listed below/above, listed above, passed to us / the council, where permitted, as permitted, as time permits, where the weather permits, tried and tested, under the framework, this framework. (Superseded by Re-check 1: whole-run only.)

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

## Re-check 1 fixes (reviews/T-494-review.md, CHANGES)
- Finding 1/2 (HIGH/MEDIUM): `_SCAFFOLD_PHRASES` no longer removes a phrase from inside a run. `_cred_clause` strips a leading comma/`and` and trailing punctuation, then recovers the run only when the phrase is the WHOLE run (`fullmatch`). So `and we are on this framework`, `and we are a supplier under the framework`, `this framework agreement`, `and we are listed above`, `and the contract passed to us`, `and we trade where permitted`, `and are tried and tested` block again. Comment updated: the phrase itself can carry a claim.
- Tests: t494 now has 24 `AROUND` must-block rows (every probe in the review table A) and `and as listed below`, `, where permitted`, `and tried and tested` as must-export. t494+t292b+t278: 203 passed, 3 xfailed.
- Re-measure (main vs branch, 59 must-block incl. the 24 AROUND tails, 23 must-export, plus 54 t292b leaks, 161 honest, 46 t278 literals): block->export is 16 tails, all of them whole-run recovery phrases from the must-export list; 0 invented tails (including every review probe and every t292b leak) go block->export. The earlier "0" claim only covered the t292b corpus; this run includes claims built around each recovery phrase.
- Findings 3-5 (re/pre on other verbs, wider `_POSSESS`, on a/the list/panel/rota) left as follow-ups.

## Re-check 2 fixes (reviews/T-494-review.md, R1/R2)
- R1: a run is split at `;`, so "and we are appointed; under the framework" left the phrase as its own run. `_cred_clause(raw, recover)` now recovers a scaffold-only run only when no earlier run in the same sentence has any words (`not any(runs[:n])`): it must open its sentence or follow a citation. Otherwise the normal `_CRED_CLAUSE` check applies (fail closed).
- R2 (trivial, done): lead strip is `and\b[\s,]*`, so "and, as listed below" and "and, this framework" now export.
- Tests: 14 `SEMI` must-block rows (all R1 examples plus semicolon variants of every other recovery phrase), plus must-export `and, as listed below`, `and, this framework`, `; under the framework`, `; where permitted` (phrase right after a citation and semicolon). t494+t292b+t278: 221 passed, 3 xfailed.
- Re-measure (main vs branch, all must-block incl. AROUND and SEMI plus t292b leaks): 0 invented tails block->export; all must-export recoveries export; honest and t278 sets: 0 block->export.

## Re-check 3 fixes (R3-1 and low findings 6, 7)
- R3-1: `under the framework` and `this framework` are removed from `_SCAFFOLD_PHRASES`: framework membership is a credential claim, so these are never recovered, whether alone, after a citation or after a semicolon. `We are a supplier [E-1] under the framework.`, `We are on the council approved list [E-1] under the framework.` and `We hold ISO 9001 [E-1]; this framework.` block (full-draft tests `FULL`). `FRAMEWORK` rows (`and, this framework`, `; under the framework`, `under the framework`, `this framework`, `and this framework`, `As Under The Framework`) moved from must-export to must-block. Honest cost: bare "under the framework" tails block again (as on main).
- Finding 6: `_RUN_LEAD` is case-insensitive. It only strips a leading "and" before the full-match check, so `And as listed below` recovers and `And we are accredited as listed below` still blocks (both tested).
- Finding 7: the `_SCAFFOLD_PHRASES` comment is rewrapped to the two conditions, framework examples dropped.
- Re-measure (132 invented tails: all must-block incl. AROUND/SEMI/FRAMEWORK, t292b leaks): 0 block->export; all must-export recoveries export; honest and t278 sets 0 block->export. t494+t292b+t278: 227 passed, 3 xfailed.
