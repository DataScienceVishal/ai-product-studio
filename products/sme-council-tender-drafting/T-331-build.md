# T-331 build: T-330 review follow-ups for `purpose_phrase_missing`

Branch `p/sme-council-tender-drafting/T-331`. Offline, no model calls. Code: `app/backend/app/tender/claimcheck.py`; tests: `app/backend/tests/test_tender_claimcheck_t331.py`.

## What changed
1. **List end (S1).** `_FOR_LIST` items may be up to 3 words (cap `{0,8}` kept, `last_end` skip kept). The list also ends at a comma before a subordinator, `as`, `which` etc. A cite before `as needed` leaves `repair as needed` as a 3-word item, which is now cut at `as` so the noun before it is tested.
2. **Scope word + generic noun.** New helper `_list_item`: the generic noun (`checks`, `management`, `support` ...) is stripped only when a non-scope, non-time word remains before it. `site management`, `contract management`, `staff support` now flag; `right-to-work checks` passes.
3. **Verb clause after `and`.** The `for` tail itself is now split at `and`/`or` and the later pieces go through the same item filter (before, `for resale and crews collect weekly` was one 5-word tail). An item is dropped as a clause when it opens with a determiner, subject pronoun (we they he she i it you there) or a cut word, or holds a finite verb (is are will can ...); a 3+ word item ending in an `-ly` adverb is dropped; a 2-word item loses only the adverb.

## xfail (documented, strict)
`for resale and staff attend.` and `for resale, and staff attend.` still flag when `attend` is unbacked. Noun + bare verb has the same shape as a noun phrase (`staff rotation`, `staff support`, which item 2 must flag); without POS tagging any rule exempting it lets invented items through. Two strict xfails in the t331 test file.

## Numbers
- Targeted tests: t331 + t330 + t326 files: 129 passed, 2 xfailed.
- `eval/t326_measure.py`: branch 1288 supported, **8 newly flagged**, qa-honest **0 of 168**, qa-unsupported 1, not in sample 7. origin/main: identical (8 flagged, 0 honest).
- `probe327_r1.py`: branch = main = 12/14 attacks caught, 1/6 honest flagged (client-led improvement). `probe327.py`: output byte-identical. `timing.py`: branch max 0.040 s on 28-63 KB (main 0.020 s).
- Crafted 30 KB linear test (11 inputs incl. `for cover, `*n, `+ and z.`, `for cover, vans and z, `*n, comma+`as`, 3-word items, `[E-1] as needed`): each < 0.5 s (new test `test_t331_crafted_list_inputs_are_linear`).
- Full backend suite on the final code tree (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres from scripts/test-env.sh): **9373 passed, 2 skipped, 48 xfailed, 0 failed** (1065 s).

## Follow-ups
- The tail-split on `and` means `for X and Y` is now tested per item with the item filter (clause items dropped); reviewer should probe `for resale and <noun phrase>` leaks.
- `_LY_NOUNS` is a small exception list for nouns ending in -ly.

## Round 2 (review C1/C2)
Code: `claimcheck.py` `_list_item` now takes the original-case words.
- **C1.** A leading article, possessive or quantifier (`_FOR_STRIP`: the a an each every all any our your their its this that these those both) is stripped and the rest of the piece is tested, instead of dropping it. Subject pronouns (`we they it ...`) and cut words still open a clause and are dropped. A capitalised `IT` followed by a word is the acronym, not the pronoun: it passes the clause test and keeps its noun (`IT` is a stopword once lower-cased, so `IT support` keeps `support` and is tested).
- **C2.** `_LY_NOUNS` and the "3+ word -ly piece is dropped" rule are gone. A trailing adverb is stripped only if it is in `_FOR_ADVERB` (daily weekly monthly annually quarterly yearly hourly nightly fortnightly regularly routinely promptly quickly locally centrally) and is not capitalised (`export to Italy` is tested whole). One narrow guard keeps the honest verb clauses out: after the adverb is stripped, a piece of 2+ words ending in a bare verb from `_FOR_BARE_VERB` (collect run attend hire ...) is a clause and dropped (`crews collect weekly`, `reuse schemes run weekly`). `emergency cover daily` and `fleet cover weekly` now flag.
- Known limit: a verb outside `_FOR_BARE_VERB` before an adverb (`staff sort weekly`) is tested as a noun phrase and flags if unbacked.

Tests (`tests/test_tender_claimcheck_t331.py`): 16 leak rows from the review probe table (flag), 12 honest rows (stay unflagged), and a `_list_item` unit test (adverb list, capital Italy, IT acronym, pronoun clause). File: 68 passed, 2 xfailed.

Numbers (final tree, `cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres from scripts/test-env.sh):
- Full suite: **9402 passed, 2 skipped, 48 xfailed, 0 failed** (521 s).
- `eval/t326_measure.py` (run from the product dir): 1288 supported, 8 newly flagged, qa-honest **0 of 168**, qa-unsupported 1, not in sample 7; output byte-identical to main (083ba0c5).
- `probe327_r1.py`: 12/14 attacks caught, honest 1/6 flagged; `probe327.py`: both byte-identical to main.

## Round 3 (review C3)
Code: `claimcheck.py` `_list_item`. The `_FOR_BARE_VERB` guard now drops a piece only when the word before the bare verb looks like a subject: a pronoun in `_FOR_PRON`, `staff/team/crew/people`, or a plural ending in `s` but not `ss`. A noun compound with a verb-shaped head (`pension review annually`, `payroll audit quarterly`, `fleet audit monthly`, `site visit weekly`, `van hire weekly`) is tested as a noun phrase again and flags, as on main.

Tests (`tests/test_tender_claimcheck_t331.py`): 10 C3 leak rows from the re-check flag (verified to fail without the fix, 10 failed); `, or we hire locally`, `, and we collect weekly`, `crews collect weekly`, `reuse schemes run weekly` stay unflagged. File: 82 passed, 2 xfailed.

## Round 4 (review C4)
Code: `claimcheck.py`. `_FOR_BARE_VERB` is split. `_FOR_BARE_VERB_RARE` (collect deliver inspect attend refill restock send run): a plural -s subject (not -ss) is enough. `_FOR_BARE_VERB_NOUN` (audit review report visit hire clean train brief return pay patrol meet): the word before the verb must be a pronoun, staff/team/crew/people, or an agent plural (-ers, -ors, -ists, or crews/teams/officers/operatives). Everything else stays a noun phrase and is tested.

Tests (`tests/test_tender_claimcheck_t331.py`): must-flag `sales review monthly`, `accounts review monthly`, `systems audit quarterly`, `contracts review monthly`, `claims review weekly`, `parts audit monthly` (after `for resale and`); honest `drivers collect weekly`, `cleaners review weekly`. Earlier clause rows (`crews collect weekly`, `reuse schemes run weekly`, `we hire locally`) still pass. t331+t330+t326 files: 180 passed, 2 xfailed.

Numbers (`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres from scripts/test-env.sh, same code tree as the commit):
- Full suite: **9424 passed, 2 skipped, 48 xfailed, 0 failed** (522 s).
- `eval/t326_measure.py`: 1288 supported, 8 newly flagged, qa-honest **0 of 168**, qa-unsupported 1, not in sample 7; output byte-identical to main 083ba0c5 (run in a worktree of main).
- `probe327.py` and `probe327_r1.py` (run from repo root with the backend path as argument): byte-identical to main (12/14 attacks caught, honest 1/6 flagged).

## Round 5 (review C5 and stop-set)
Code: `claimcheck.py` `_list_item`. For noun-verbs (audit review report visit hire clean train brief return pay patrol meet) the subject must be a pronoun or an agent plural (-ers/-ors/-ists, crews/teams/officers/operatives); `staff/team/crew/people` now count only before the rarely-noun verbs. New `_FOR_NON_AGENT_PL` stop-set (orders ledgers registers transfers rosters checklists floors corridors filters containers papers letters numbers meters counters doors lists folders) is never an agent subject for noun-verbs. `goods deliver weekly` is untouched (rarely-noun group).

Tests: must-flag `payroll and team brief weekly`, `staff review annually`, `crew brief daily`, `team meet weekly`, `orders review monthly`, `registers audit weekly`, `checklists review weekly`, `floors clean daily`; honest `staff collect weekly` added. t331+t330+t326 files: 189 passed, 2 xfailed.

Numbers: full suite **9433 passed, 2 skipped, 48 xfailed, 0 failed** (562 s, same code tree as the commit). `t326_measure`: 1288 supported, 8 newly flagged, qa-honest 0/168, byte-identical to main 083ba0c5; `probe327.py` and `probe327_r1.py` byte-identical to main.
