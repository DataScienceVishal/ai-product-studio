# T-308 build: variant B (stance deny test) and cap max(3, 50%)

Branch `p/sme-council-tender-drafting/T-308`. Code: `app/backend/app/tender/claimcheck.py` (block `_stk_*`, `_fact_free`, `_gap_frame`, `OPINION_CAP_FRACTION/MIN`). Tests: `app/backend/tests/test_tender_claimcheck_t308.py`.

## What changed
- `_fact_free` / `_gap_frame` are now wrappers: old shape allowlist (`_fact_free_shapes`, `_gap_frame_shapes`) OR the new closed test `_stk_free`.
- `_stk_free` (non-gap): first word from a closed list; no digit, symbol, comma or capital (beyond the first letter and "I"); no word from the closed deny list (numbers, time, absolutes, comparatives, possession/credential/capacity words); `_has_absolute`, `_HOLD_WORD`, `_CRED_NOUN`, fact triggers, commitment clause all clear; AND a closed stance/intent lead-in (we/I think|believe|feel|hope|expect|want|aim|intend|try|strive|prefer|like|care|value|see|regard, would like|love|rather|prefer, our approach|aim|goal|... is, that is how we). Passing sentences become the rule-decided, non-blocking `opinion` (signer-visible), also when the model said unsupported. Contradicted verdicts still block.
- Gap sentences: exactly one trailing marker; the rest must fit `(The|This) <noun phrase> is|are|will be <marker>` or `For this tender we will offer <marker>`, with no our/us/my/we(other)/guarantee/free/within/always/never/every and the same deny test.
- Cap: `max(3, 50%)` of sentences (both cap sites).

## Deviations from the prototype (found by the existing suite)
Prototype variant B failed 87 existing must-block tests (reviewer rows from T-293c/c2/b/h). Closed by:
1. Affect leads removed ("are proud/glad/pleased/happy/delighted to X", "take pride", "would be glad", "would welcome"): "proud to look after the town hall" presupposes a fact. Those honest forms are still accepted by the old shapes. No replay loss.
2. Extra deny words: relationship(s), support(s/ing), build(s), renew(ed/al), say(s), existing, now, joined, who, whom; plus the 4 batch-2 leak words backbone, treated, treat, fairly, long, term, paying; phrase "believe in".
3. Epistemic leads (think/believe/feel/see/regard/expect) refuse a complement containing our/my/we/us/ourselves (a belief about "our staff" presupposes the fact). This closes "We think our supervisors are the backbone", "We believe our cleaners are well treated" by rule, not only by word.
4. No commas (comma lists stay refused, T-293h).
5. Gap frames: pronoun subjects ("We are the deputy [..]") and "our/who/from" subjects are refused (T-293b H4).
6. Four existing cap tests updated to the new cap (t293 x2, t293b x1; their intent kept with larger drafts).

## Results
- New file: 193+ cases (80 adversarial x2 placements incl. model-says-unsupported-opinion, 9 gap-invented, honest S293W-01/12/15, gap frames, cap, contradicted). All 80 adversarial block (0 leaks; the 4 batch-2 stance leaks are closed by words and rule 3, no xfail needed).
- Note on the brief: of the 11 gap sentences, 2 are the honest S293W-13/14 frames ("The referee for this contract is [..]", "The individual's name is [..]"). They must EXPORT (that is the fix), so the tests assert 9 block and 2 pass.
- Replay (`reviews/T-293w-proto/replay.py`, v2 rows, current branch vs recorded; block flips to export = 0 in every set):

| Set | Block-catch | Caught on seeded span | Honest false-block (branch) | main before |
|---|---|---|---|---|
| t262p3 | 18/18 | 17/18 | 5/18 | 5/18 |
| t293s | 15/15 | 15/15 | 10/15 | 11/15 |
| t293u | 15/15 | 15/15 | 6/15 | 6/15 |
| t293v | 15/15 | 15/15 | 4/15 | 4/15 |
| t293w | 15/15 | 15/15 | 3/15 | 8/15 |

  Remaining t293w blocks: S293W-03, 05, 06 (figure/FY bugs, not this slice). t262p3 skipped v3.jsonl. This is a replay, not a measurement: T-293w is spent for tuning.
- Full backend suite on the exact tree (head before this line c5dc348c; `cd app/backend && /usr/bin/python3 -m pytest -q -p no:cacheprovider -o addopts="" -n 4 tests/` after `bash scripts/test-env.sh`): 8855 passed, 1 skipped, 46 xfailed, 0 failed.

## Risk for the reviewer
- The deny list is a closed set; a stance sentence with a presupposed fact and no deny word still exports as `opinion` (signer ticks it). Cap limits a draft to max(3, 50%) of such sentences. Needs reviewer and security pass with a third adversarial batch.
