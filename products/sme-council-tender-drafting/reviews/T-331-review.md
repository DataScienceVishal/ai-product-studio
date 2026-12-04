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
