# T-331 review: `purpose_phrase_missing` list end, scope word + generic noun, verb clause after `and`

Branch `p/sme-council-tender-drafting/T-331`, head `15c30b60`, compared with `origin/main` (`083ba0c5`). Offline, no model calls. Detached worktrees for the branch and main.

## Verdict: CHANGES

The three targeted fixes work and cost nothing on the honest set. But the new tail split (item 3) runs the `for` tail's later pieces through `_list_item`, which **drops** any piece that starts with a determiner, quantifier or `it`/`there`/`you`. Main tested the whole tail, so invented items that main caught now pass: `for payroll and the pension scheme`, `for resale and our VIP clients`, `or any emergency call-outs`, `and IT support`. That is a regression in catching a common drafting pattern (C1). The fix is small and has been checked: strip the determiner, don't drop the item. It costs nothing on the honest set (numbers below).

## Evidence

| Check | Branch | Main |
|---|---|---|
| Full backend suite (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""`, Postgres via scripts/test-env.sh, exact head tree) | **9373 passed, 2 skipped, 48 xfailed, 0 failed** (1052 s) | n/a |
| `eval/t326_measure.py` | 1288 supported, 8 newly flagged, **qa-honest 0 of 168**, qa-unsupported 1, not in sample 7 | identical (output byte-identical) |
| `probe327_r1.py` | 12/14 attacks caught, honest 1/6 | byte-identical |
| `probe327.py` | output byte-identical to main | |
| `timing.py` (28-63 KB) | max 0.040 s | max 0.039 s |
| Reviewer-built 30 KB adversarial inputs (17: comma+`which`/`as`/`e.g` with no end, 3-word items with no terminator, and/or chains, `for and `*n, cites + `as needed`, nested `for` in lists, -ly items, 30 KB of spaces/commas, one huge list with and without `, which`) | worst **0.027 s** | worst 0.022 s |

Linear time is fine: `_FOR_LIST` is still anchored at `m.end()` with bounded quantifiers (`{0,8}` items of `{0,2}` extra words), and `last_end` still skips consumed tails.

### Probe table (reviewer-made; evidence RUV = resale/reuse/repair passages, E32 = "Payroll, right-to-work, TUPE administration, insurance", CL = "Old stock is sent to resale.")

Expect flag (invented item):

| Span | main | branch |
|---|---|---|
| for resale and the VIP lounge | flag | **pass (NEW leak)** |
| for resale and our VIP clients | flag | **pass (NEW leak)** |
| for resale or any emergency call-outs | flag | **pass (NEW leak)** |
| for resale and both / those / each VIP ... | flag | **pass (NEW leak, x3)** |
| responsible for payroll and the pension scheme (E32) | flag | **pass (NEW leak)** |
| responsible for payroll and all pension advice (E32) | flag | **pass (NEW leak)** |
| for resale and IT support | flag | **pass (NEW leak)**: `it` is in `_FOR_DET`/`_FOR_PRON` |
| for resale and emergency cover daily | flag | **pass (NEW leak)**: 3-word -ly item dropped |
| for resale and fleet cover weekly | flag | **pass (NEW leak)** |
| for resale and export to Italy | flag | **pass (NEW leak)**: `Italy` read as an -ly adverb |
| for resale and VIP cover / emergency fleet cover / VIP use only | flag | flag |
| for resale, reuse and VIP cover, so that / including / e.g. ... | pass | **flag (fixed)** |
| payroll, site management and TUPE administration | pass | **flag (fixed)** |
| payroll, contract support duties and TUPE administration | pass | **flag (fixed)** |
| payroll, the pension scheme and TUPE administration | pass | pass (old T-330 leak, same root cause as C1) |
| for resale, reuse and VIP cover, then sold / plus vans | pass | pass (old: list end misses `then`, `plus`) |
| for resale, reuse and repair, as well as VIP cover / , VIP cover. | pass | pass (old) |
| for resale, reuse and VIP fleet cover duty, as needed (4-word item) | pass | pass (old: item cap) |

Expect pass (honest):

| Span | main | branch |
|---|---|---|
| for resale and reuse / the reuse schemes / repair of vans | pass | pass |
| for resale, reuse and (van / in-house) repair, as needed / which we review | pass | pass |
| for resale and we repair vans in house / staff are briefed / is checked / then sold | pass | pass |
| for resale and reuse schemes run weekly | flag | **pass (fixed)** |
| payroll, right-to-work checks / insurance / TUPE administration + `, as set out` / `, which includes` / `, since 2019` | pass | pass |
| payroll, contract administration and insurance (ev "administration of the contract") | pass | pass |
| payroll, site management and insurance (ev "management of the site") | pass | pass |
| payroll, contract management and insurance (ev "managing the contract") | pass | **flag (new, low)**: `management` vs `managing` stems differ |
| for resale and kept dry / sold quickly / logged daily / priced fairly / not wasted / or else scrapped | flag | flag (old: verb-only clause after `and`, same family as the documented xfail) |

## Critical issues

### C1. Determiner-led items after `and`/`or` inside the `for` tail are now dropped (regression)
`app/backend/app/tender/claimcheck.py:2195` (`_list_item`), reached from the new tail split at `:2227`.
`if not iw or iw[0] in _FOR_DET or ...: return []`. Before T-331 the tail `resale and the VIP lounge` was tested as one word list, so `VIP`/`lounge` flagged. Now `the VIP lounge` is a separate piece that opens with a determiner, so it is thrown away as a "clause". The same goes for `our`, `any`, `all`, `each`, `both`, `those`, and for `IT` (lower-cased to `it`). `for payroll and the pension scheme` is exactly how a drafting model pads a responsibilities line, and main caught it. Ten probe rows regress.
**Fix:** a leading article/possessive/quantifier is not what makes something a clause. Strip it and test the rest; keep returning `[]` for subject pronouns, cut words and finite verbs. Checked as a monkeypatch (strip `_FOR_DET - {which, whom, who, us, you, them, it}` before the existing logic): all eight determiner rows flag again, the T-330 comma-list row `payroll, the pension scheme and TUPE administration` flags too, no honest probe changes, and `t326_measure.py` stays **8 flagged, qa-honest 0 of 168**. `IT support` needs its own handling (`it` followed by a noun, or keep the old whole-tail test for that piece). Add strict tests for `and the/our/any/each <invented noun>` in the tail and in the comma list.

### C2. A 3+ word piece ending in an -ly word is dropped whole (regression, narrower)
`claimcheck.py:2202`. `emergency cover daily`, `fleet cover weekly` and `export to Italy` now pass where main flagged them. This buys the honest `reuse schemes run weekly`, so it is a real trade-off. **Required:** either (a) strip the adverb and test the rest when the remaining words have no verb-like shape, or (b) keep the rule and record the trade-off with strict xfail tests for `and emergency cover daily` / `and fleet cover weekly`, plus a line in the build note. Option (b) is acceptable; leaving it undocumented is not. Proper nouns (`Italy`, `Sicily`) should not count as adverbs: skip words that were capitalised in the span.

## Suggestions / follow-ups (non-blocking)
1. `_LY_NOUNS` is a hand-made list and will drift. Cheaper and more general: treat `-ly` as an adverb only when the word minus `ly` is itself a word in the span's or the evidence's vocabulary, or use a short adverb list (`daily weekly monthly quarterly annually only quickly locally regularly promptly fairly ...`) instead of an exception list of nouns. Either way, keep proper nouns out.
2. The list end now recognises `, as/which/so/including/e.g. ...` but not `, then`, `, plus`, `, as well as`, or a trailing appositive `, VIP cover.` (old leaks, unchanged).
3. Items of 4+ words still make the list fail to match at all (`VIP fleet cover duty, as needed`), and then only the first item is tested. Consider letting an over-long item end the list at the previous item instead of dropping the whole list (old).
4. `contract management` vs evidence `managing the contract` now flags (`management`/`managing` stems differ). Honest cost on the measured set is 0, but `_stem` could map `-ment` nouns to their verb stem.
5. Verb-only clauses after `and` (`and kept dry`, `and sold quickly`, `and priced fairly`) still flag on both main and branch. Same family as the documented `staff attend` xfail; worth one strict xfail so the limit is visible.
6. Tests: `test_t331_crafted_list_inputs_are_linear` uses `process_time` with a 0.5 s bar. Fine, but put the reviewer's no-terminator and `for and `*n inputs in it too.

## What is good
- The list end at a comma plus subordinator is generic (a word class, not phrase strings) and stays linear.
- `_list_item` collects the item rules in one documented helper; the scope-word guard on the generic-noun strip is the right shape (`site management` flags, `right-to-work checks` passes).
- The finite-verb and subject-pronoun clause tests are sound; the xfails are honest and strict.
- Honest cost unchanged: 0 of 168 qa-honest; probe327 outputs byte-identical to main.

## Re-check 1 (head `64255546`, compared with main `083ba0c5`)

### Verdict: CHANGES

C1 and C2 are fixed, and the honest set is unchanged. But the new `_FOR_BARE_VERB` guard opens a leak that main does not have (C3 below). Many of the words in the list are also ordinary nouns (`audit review report visit hire run clean return pay meet brief patrol`). So an invented compound noun plus a frequency adverb gets dropped as a "clause": `for payroll and pension review annually`, `payroll audit quarterly`, `fleet audit monthly`, `site visit weekly`. These are realistic padding lines for a drafting model, and main flags every one. The fix is one condition and has been checked (numbers below).

### Evidence

Commands. The branch was run in `/home/user/wt-T331`. Main was run in a detached scratch worktree at `083ba0c5`. A third tree was a scratch copy of the branch with the fix suggested below applied. The probe script was a reviewer-made `probe.py` (62 rows) that calls `cc.purpose_phrase_missing(span, ev, ev)`, with RUV and E32 evidence as in the first review.

| Check | Branch 64255546 | Main 083ba0c5 |
|---|---|---|
| `pytest tests/test_tender_claimcheck_t331.py` | 68 passed, 2 xfailed | n/a |
| `pytest -n 4 tests/test_tender_claimcheck*.py` (subset, no DB) | **7180 passed, 48 xfailed, 0 failed** (235 s) | n/a |
| `eval/t326_measure.py` | 1288 supported, 8 newly flagged, **qa-honest 0 of 168**, qa-unsupported 1, not in sample 7 | byte-identical (md5 9697...aa8c) |
| `probe327.py` / `probe327_r1.py` (12/14 caught, honest 1/6) | byte-identical to main | |

I did not rerun the full suite. The change is confined to `_list_item`, and the claimcheck subset is green.

**Original C1/C2 rows: all fixed** (main flags, branch flags):
`and the VIP lounge`, `and our VIP clients`, `or any emergency call-outs`, `and both/those/each VIP ...`, `payroll and the pension scheme`, `payroll and all pension advice`, `and IT support`, `and emergency cover daily`, `and fleet cover weekly`, `and export to Italy`. Also fixed (main passed it, branch flags): `payroll, the pension scheme and TUPE administration`.

**Honest rows** (all pass on the branch): `and reuse`, `and the reuse schemes`, `and repair of vans`, `and our reuse schemes`, `and all repair`, `and it is checked`, `and that is checked`, `and all are checked`, `and each is logged`, `and both are logged`, `payroll and the insurance`, `payroll, the insurance and TUPE administration`. Improved versus main (main flags, branch passes): `reuse schemes run weekly`, `crews collect weekly`, `or we hire locally`, `reuse weekly`, `repair daily`, `it gets checked`, `payroll and right-to-work checks`.

**New leak rows** (invented item: main flags, branch **passes**):

| Span | main | branch |
|---|---|---|
| responsible for payroll and pension review annually (E32) | flag | **pass** |
| responsible for payroll and payroll audit quarterly (E32) | flag | **pass** |
| responsible for payroll and pension report monthly (E32) | flag | **pass** |
| for resale and fleet audit monthly | flag | **pass** |
| for resale and site visit weekly | flag | **pass** |
| for resale and van hire weekly | flag | **pass** |
| for resale and the vehicle hire weekly | flag | **pass** |
| for resale and VIP review quarterly | flag | **pass** |
| for resale and fleet clean weekly | flag | **pass** |
| for resale and emergency call-out run nightly | flag | **pass** (could be read either way) |

The same items without the adverb (`and van hire`, `and fleet audit`) still flag. So the hole is exactly "noun + verb-shaped noun + listed adverb".

### Critical issues

#### C3. `_FOR_BARE_VERB` drops invented noun compounds whose head noun can also be a verb (regression versus main)
`app/backend/app/tender/claimcheck.py:2221` (list at `:2168`). After the adverb is stripped, any 2+ word piece ending in `audit/review/report/visit/hire/...` returns `[]`. In a verb clause, the word before the bare verb is a subject: a plural noun (`crews`, `schemes`), a collective noun (`staff`) or a pronoun (`we`). In a noun compound, the word before it is a singular modifier (`pension`, `fleet`, `site`, `payroll`).
**Fix (checked in a scratch copy):** drop the piece only when the word before the verb looks like a subject:
```python
if len(iw) > 1 and iw[-1] in _FOR_BARE_VERB and (iw[-2] in _FOR_PRON or iw[-2] in ("staff", "team", "crew", "people")
        or (iw[-2].endswith("s") and not iw[-2].endswith("ss"))):
    return []
```
Results with this fix:
- All 10 leak rows flag again. All the C1/C2 rows still flag. Every honest and improved row above still passes, including `reuse schemes run weekly`, `crews collect weekly`, `or we hire locally` and `and we collect weekly`. `staff train monthly` passes, which is correct because it is a clause.
- `t326_measure.py`, `probe327.py` and `probe327_r1.py` give byte-identical output (qa-honest 0 of 168).
- Claimcheck subset: 7179 passed. The one failure, `t262p2::test_e_active_spec_is_still_v2_and_freeze_is_clean`, comes from the scratch copy sitting outside git and is not a code failure.
- The pronoun clause in the fix is required. Without it, `, or we hire locally` and `, and we collect weekly` regress (3 T-331 tests fail).

Add strict tests for `payroll and pension review annually`, `fleet audit monthly`, `site visit weekly` (flag) and keep `crews collect weekly` / `reuse schemes run weekly` (pass).

### Follow-ups (non-blocking: same on main or no worse)
1. `for resale and IT.` passes on both main and branch. A bare `IT` is read as a pronoun or stopword.
2. `for resale and these get repaired.` flags on both, because `get` is not in `_FOR_FINITE`. It is in the same family as the `staff attend` xfail.
3. The subject heuristic in C3 misses singular subjects (`the crew collect weekly` after the determiner strip becomes `crew collect`, which the collective-noun list covers; `the depot run weekly` would not be covered). This is acceptable: it fails toward flagging, not toward leaking.
4. Earlier follow-ups 2 to 6 from the first review still stand.

## Re-check 2 (head `c81e9e0f`, compared with main `083ba0c5`)

**Verdict: CHANGES** (one narrow regression from the subject condition I suggested in Re-check 1; everything else checks out).

### Evidence
- Diff since `692f9039`: `claimcheck.py` lines 2221-2224 match the Re-check 1 condition verbatim (`_FOR_PRON` or staff/team/crew/people or plural `-s` not `-ss`). Only other changes are tests and the build note.
- `tests/test_tender_claimcheck_t331.py`: **82 passed, 2 xfailed** (12.3 s). The 10 C3 leak rows are in the new flag test and pass (flagged); the 4 honest clause rows (`or we hire locally`, `and we collect weekly`, `and crews collect weekly`, `reuse schemes run weekly`) stay unflagged.
- `tests/test_tender_claimcheck*.py -n 4`: exit code 0, all dots apart from the known `x` xfails.
- `eval/t326_measure.py`: `qa-honest 0 qa-unsupported 1 not-in-qa-sample 7`, honest(yes) 168. qa-honest is still **0/168**.

### New invented rows (branch vs main `083ba0c5`, same evidence as the tests)
| Row | main | branch |
|---|---|---|
| for resale and contracts review monthly. (RUV) | flag | **pass (leak)** |
| for resale and accounts audit quarterly. (RUV) | flag | **pass (leak)** |
| responsible for payroll and sales review monthly. [E-32] | flag | **pass (leak)** |
| responsible for payroll and accounts review monthly. [E-32] | flag | **pass (leak)** |
| responsible for payroll and systems audit quarterly. [E-32] | flag | **pass (leak)** |
| for resale and claims review weekly. (RUV) | flag | **pass (leak)** |
| for resale and parts audit monthly. (RUV) | flag | **pass (leak)** |
| for resale and vans service weekly. (RUV) | flag | pass (`service` not a bare verb, so this is an existing path; follow-up) |
| for resale and premises check / goods check weekly. (RUV) | flag | flag |
| for resale and staff training weekly. (RUV) | flag | flag |
| for resale and drivers collect weekly. (RUV) | flag (false positive) | pass (correct) |

### C4 (new, blocking): plural-form noun modifiers are read as clause subjects
`app/tender/claimcheck.py:2221-2224`. The `iw[-2].endswith("s")` arm treats any plural-looking word before a noun-verb as a subject. Compound nouns with plural-form modifiers are ordinary tender wording ("sales review", "systems audit", "accounts review", "claims review"), so an unsupported "payroll and sales review monthly" now passes where main flagged it. That is a realistic regression against main on the false-negative side, which is the side this checker exists to protect. My Re-check 1 condition was too broad; this one is on me.

**Fix (pick one, keep all current tests green):**
1. Split `_FOR_BARE_VERB` into verbs that are rarely nouns (`collect`, `deliver`, `inspect`, `attend`, `refill`, `restock`, `send`, `run`) and noun-verbs (`audit`, `review`, `report`, `visit`, `hire`, `clean`, `train`, `brief`, `return`, `pay`, `patrol`, `meet`). Accept a plural `-s` subject only for the first group. For noun-verbs, require `_FOR_PRON`, staff/team/crew/people, or an agent plural (`iw[-2].endswith(("ers", "ors", "ists"))` or `crews`/`teams`/`officers`/`operatives`). `reuse schemes run weekly` keeps passing because `run` is in the first group.
2. Minimal option: a stop-set of plural-form modifiers that are never subjects here (`sales`, `accounts`, `systems`, `claims`, `parts`, `goods`, `services`, `operations`, `works`, `premises`, `contracts`, `assets`, `records`, `payments`, `materials`, `facilities`), checked before the `-s` arm.

Add the five E-32/RUV leak rows above to the flag test, plus `drivers collect weekly` and `cleaners review weekly` to the honest test.

### Follow-ups (not blocking)
- `vans service weekly` passes on the branch (main flagged it). It is unrealistic wording and goes through the generic/adverb path, not C4.

## Re-check 3 (head `1c643458`, round 4 diff vs `bdf278b0`; rows compared with main `fb7818b1`, `083ba0c5` and merge-base `97d9a1e5`)

**Verdict: CHANGES** (C4 as written is closed; the same false-negative class remains through the singular `staff/team/crew/people` arm, which is a branch regression against main. One-line fix below.)

### Evidence
- Diff since `bdf278b0`: `claimcheck.py` 2168-2173 (split into `_FOR_BARE_VERB_RARE` / `_FOR_BARE_VERB_NOUN`, `_FOR_AGENT_PL`) and 2225-2230 (subject test). No new regex: set lookups and `endswith` only. Probe timings 0.0-0.5 ms per row.
- `tests/test_tender_claimcheck_t331.py t330.py t326.py -n 4`: **180 passed, 2 xfailed** (9.3 s).
- `eval/t326_measure.py` (from product root, `PYTHONPATH=app/backend`): supported 1288, newly flagged 8, `qa-honest 0 qa-unsupported 1 not-in-qa-sample 7`. qa-honest still **0/168**.
- Probe script ran the same rows against four extracted trees (main tip, `083ba0c5`, `bdf278b0`, head); main tip and `083ba0c5` agree on every row.

### (1) C4 rows: closed
| Row (RUV evidence unless marked E32) | main | bdf278b0 | head |
|---|---|---|---|
| for resale and sales review monthly. | flag | pass | **flag** |
| payroll and sales review monthly. [E-32] | flag | pass | **flag** |
| payroll and accounts review monthly. [E-32] | flag | pass | **flag** |
| payroll and systems audit quarterly. [E-32] | flag | pass | **flag** |
| for resale and contracts review monthly. / accounts audit quarterly. | flag | pass | **flag** |
| for resale and works report / operations review / payments audit / facilities visit / materials return (adverb) | flag | pass | **flag** |
| payroll and benefits review annually / expenses audit monthly / wages review monthly [E-32] | flag | pass | **flag** |
| payroll, sales review monthly and TUPE administration. [E-32] (mid-list) | pass | pass | **flag** (better than main) |
| payroll, insurance and records audit annually. [E-32] | pass | pass | **flag** (better than main) |
| for resale, repair and assets audit quarterly. | pass | pass | **flag** (better than main) |
| for resale, sales review monthly, and repair. (Oxford comma) | pass | pass | **flag** |
| for resale and Sales Review monthly. (title case) | flag | pass | **flag** |
| for resale and vehicles clean weekly. / premises clean daily. | flag | pass | **flag** |
| payroll and timesheets audit / returns audit monthly. [E-32] | flag | pass | **flag** |

### (2) C1-C3 not reopened
`emergency fleet cover and repair` flag, `VIP cover and repair [E-1] as needed` flag, `site management` (E32) flag, `VIP checks` flag, `pension review annually` / `fleet audit monthly` / `van hire weekly` flag; `reuse and repair` and `right-to-work checks` pass. All as in Re-check 2.

### (3) Honest agent-plural rows still pass
drivers collect, cleaners review, supervisors audit, inspectors visit, specialists report, officers patrol nightly, operatives clean daily, teams train quarterly, crews return weekly, managers meet monthly, auditors audit annually, volunteers collect weekly, `, and we audit quarterly`, `and they report monthly`, `crews collect weekly` (CL), `reuse schemes run weekly`, `, or we hire locally` (CL): all **pass** on head (main flagged most as false positives).

### C5 (blocking): singular collective nouns before a noun-verb are read as subjects
`app/tender/claimcheck.py:2227` (`subj in ("staff", "team", "crew", "people")`) applies to `_FOR_BARE_VERB_NOUN` as well as the rare verbs. `team brief`, `staff review`, `crew brief`, `team meet(ing)` are everyday UK compound nouns, so invented items pass where main flagged them:

| Row | main | head |
|---|---|---|
| for resale and team brief weekly. | flag | **pass (leak)** |
| responsible for payroll and team brief weekly. [E-32] | flag | **pass (leak)** |
| responsible for payroll and staff review annually. [E-32] | flag | **pass (leak)** |
| for resale and crew brief daily. | flag | **pass (leak)** |
| for resale and team meet weekly. | flag | **pass (leak)** |
| responsible for payroll and people review quarterly. [E-32] | flag | **pass (leak)** |
| for resale and staff train weekly. | flag | pass |

This came in with round 3 from the condition I wrote in Re-check 1, and I missed it in Re-check 2. It is the same issue as C4 (a noun modifier read as a clause subject), just singular rather than plural.

**Fix:** for `_FOR_BARE_VERB_NOUN`, accept only `_FOR_PRON` or an agent plural (`-ers/-ors/-ists`, `_FOR_AGENT_PL`). Keep `staff/team/crew/people` for `_FOR_BARE_VERB_RARE` only (`so staff attend`, `crew collect`). No current test uses staff/team/crew/people plus a noun-verb as an honest clause (grep of `tests/`), so the existing rows stay green. Add `team brief weekly`, `staff review annually` (E32) and `crew brief daily` to the must-flag test.

### Follow-ups (not blocking)
- The `-ers/-ors/-ists` agent test also matches non-agent plurals: `orders review monthly`, `ledgers review monthly`, `registers audit quarterly`, `transfers audit monthly`, `rosters review weekly`, `checklists review monthly` (E32), and `floors/corridors/filters/containers clean daily|weekly` (RUV) all pass on head, while main flags them. The wording is less natural than C4/C5 (and `suppliers audit annually` is truly ambiguous). A small stop-set (`orders ledgers registers transfers rosters checklists floors corridors filters containers papers letters numbers meters counters doors`) would close the likeliest cases.
- Rare verbs with a non-agent plural still pass: `goods deliver weekly`, `parcels deliver daily`, `sales collect weekly`, `sites inspect monthly`, `premises inspect weekly`. This is unnatural wording and the design accepted in Re-check 2.
- `orders review monthly` in the middle of a list (`payroll, orders review monthly and insurance`) passes on main too. Pre-existing.
- `vans service weekly` (from Re-check 2) is unchanged.

## Re-check 4 (head `fe70125a`, round 5 diff vs `ea96463d`; rows compared with main `fb7818b1` and round-4 head `1c643458`)

**Verdict: PASS.**

### Evidence
- Diff: `claimcheck.py` 2174-2176 adds `_FOR_NON_AGENT_PL`. In 2230-2234, `staff/team/crew/people` now counts as a subject only before `_FOR_BARE_VERB_RARE`, and the noun-verb agent arm skips anything in the stop-set. Still set lookups and `endswith` only, with no regex. Probe rows took 0.0-0.4 ms each.
- `tests/test_tender_claimcheck_t331.py t330.py t326.py -n 4`: **189 passed, 2 xfailed** (9.3 s).
- `eval/t326_measure.py`: supported 1288, newly flagged 8, `qa-honest 0 qa-unsupported 1 not-in-qa-sample 7`. Unchanged; qa-honest is still **0/168**.

### C5 closed (main / 1c643458 / fe70125a)
| Row (RUV unless marked E32) | main | r4 | r5 |
|---|---|---|---|
| for resale and team brief weekly. | flag | pass | **flag** |
| payroll and team brief weekly. [E-32] | flag | pass | **flag** |
| payroll and staff review annually. [E-32] | flag | pass | **flag** |
| crew brief daily / team meet weekly / staff train weekly | flag | pass | **flag** |
| payroll and people review quarterly / crew visit monthly / team report monthly [E-32] | flag | pass | **flag** |
| payroll, team brief weekly and TUPE administration. [E-32] (mid-list) | pass | pass | **flag** |
| for resale, repair and staff review annually. | pass | pass | **flag** |
| for resale and Team Brief weekly. (title case) | flag | pass | **flag** |

### Stop-set works
These rows were all pass in r4 and all **flag** in r5: orders review / ledgers review / registers audit / transfers audit / rosters review / checklists review (E32); corridors / filters / containers / doors clean (RUV); meters audit; `for resale, orders review monthly, and repair.` and `payroll, insurance and ledgers audit annually` (mid-list, which main lets pass); `Orders Review monthly` (title case).

### C1-C4 still closed
- C4: sales review, accounts review (E32), systems audit (E32), claims review, and `payroll, sales review monthly and TUPE administration` all flag.
- C1-C3: emergency fleet cover and repair, VIP cover and repair [E-1] as needed, site management, VIP checks, pension review annually, fleet audit monthly and van hire weekly all flag. `reuse and repair` and `right-to-work checks` pass.

### Honest rows pass
staff collect weekly, drivers collect weekly, supervisors audit monthly, cleaners review, inspectors visit, specialists report, officers patrol, operatives clean, teams train, crews return, managers meet, auditors audit, staff attend weekly, crew collect daily, `, and we audit quarterly`, `and they report monthly`, `crews collect weekly` (CL), `reuse schemes run weekly`, `, or we hire locally`, `, so staff attend`: all **pass**.

### Follow-ups (not blocking)
- The stop-set is a closed list, so other non-agent `-ers` plurals still pass where main flags: `trailers clean weekly`, `computers audit monthly`, `vouchers audit monthly`. This is a known limit of the heuristic. Extend the list when real drafts show such cases, or test the plural against a person-noun list.
- Rare verbs with a non-agent plural (`goods deliver weekly`, `sites inspect monthly`) are unchanged since Re-check 3 and accepted by design.
- `vans service weekly` is unchanged (Re-check 2).
