Verdict: CHANGES

# T-324 review: draft:v5 (inactive), tune_v4 accepts v5

Branch `p/sme-council-tender-drafting/T-324`, commit `0e38899c`, diff `git diff main...0e38899c -- products/` (4 files, +84/-3).
Blindness rule kept: `eval/probes/T-324/` was not opened or listed (my overlap scan skipped that directory).

## Summary

The code part is clean and does what the brief asks. One problem with the prompt wording should be fixed before the one-shot
sealed T9 run spends the new blind set and most of the ~$0.154 left in tuning_v4.

| Brief requirement | Result | Evidence |
|---|---|---|
| v2 text verbatim + at most 3 short rules | Yes | `DRAFT_V5_SYSTEM = DRAFT_V2_SYSTEM.replace(_V2_JSON, _V5_RULES + _V2_JSON)` (draft.py:278); `_V2_JSON` is asserted unique (draft.py:250); the test checks the head/tail |
| Rule A: wider scope -> supported fact AND marker | Yes, but one scope word points the wrong way (C1) | draft.py:272-274 |
| Rule B: answer or mark every sub-part | Yes | draft.py:275 |
| Rule C: no added purpose/mechanism/scope | Yes | draft.py:276 |
| No self-check block | Yes | `test_v5_has_no_self_check_block` |
| INACTIVE, v2 text/SHA unchanged | Yes | `DRAFT_SPEC is DRAFT_SPEC_V2`; `draft_spec_sha256("v2") == V2_SHA`; all spec SHAs distinct |
| Freeze check unaffected | Yes | `run.current_freeze_problems()` -> `[]` |
| Example phrases invented, not in evidence | n/a: v5 has no quoted examples at all | The only quoted example is v2's own (untouched) |
| No wording from spent T-323 sealed items / L4 failures | Yes | 4-gram scan of the added block against `eval/probes/T-323/items.json` and all L4 result/review files: the only shared 4-grams are generic ("needs firm input marker", "passage does not state", which v2 already says). No item topic words (GDPR, safeguarding, eco-label, pesticide, turnover, miles) appear |
| tune_v4 accepts v5, phase/group/cap unchanged | Yes | Only the `--spec` choices tuple and the docstring changed; `PHASE`, `GROUP`, `task_cap()` untouched; run path resolves through `dr.DRAFT_SPECS[a.spec]` (tune_v2.py:102) |

Tests (no live calls; local Postgres):
```
cd app/backend && PYTHONPATH=../.. /usr/bin/python3 -m pytest -q -o addopts="" tests/test_tender_draft_v4.py tests/test_tender_tune_v2.py tests/test_tender_l4.py
84 passed, 1 skipped in 26.00s
cd products/sme-council-tender-drafting && /usr/bin/python3 -c "from eval import run; print(run.current_freeze_problems())"
[]
```

## Critical issues

### C1. Rule A's "a larger distance" points the wrong way for the threshold trap v4 actually failed
`app/backend/app/tender/draft.py:272`: `(all, every, 100%, a larger distance, a longer period or more years, a broader category)`.

Why it matters: the distance failure seen in T-323 (reviews/T-323-T9-check.md section 4, the "5 miles vs 10 miles" substitution)
is a question asking for a **tighter** threshold than the passage gives. That is a stronger claim, but in distance terms it is
*smaller*, not larger. A model that reads the list literally sees "question 5 < passage 10, not a larger distance" and does not
apply rule A, which is the exact case where it then puts in the narrower-scope cited figure. The same applies to "a higher
percentage" or "a shorter response time". Rule A is the whole point of v5, and the sealed T-324 set can only be used once, so
the wording has to be right before the run. This is a design flaw in the prompt, not a held-out leak. Generic wording fixes it
and copies nothing from any item.

Fix (one phrase, still generic). Replace "a larger distance" with "a stricter threshold or a different distance". Better, put
the trigger in terms of the claim, for example: "If the question asks you to confirm more, or something stricter, than the cited
passage states (all, every, 100%, a different distance or threshold, a longer period or more years, a broader category)...".
Then re-run the tests. Rule A will need its own SHA, but nothing else changes.

## Suggestions (non-blocking)

1. `tests/test_tender_draft_v4.py:264-273` `test_v5_example_phrases_are_not_in_demo_data_or_library` tests almost nothing
   in practice. `quoted` is empty, so the loop never runs, and `"all" in added` is true for any text containing "all"
   (for example "finally"). Keep the guard against future quoted examples, but assert `quoted == []` outright, which is the
   current design. Check whole words with `\b...\b` regexes.
2. `tests/test_tender_draft_v4.py:259`: the held-out word list holds the L4 topics but none of the spent T-323 item topics.
   Add `gdpr`, `safeguarding`, `eco-label`, `pesticide`, `turnover`, `miles`, `ds0`, `ds1` so that a later edit to v5 cannot
   copy T-323 wording into the prompt.
3. `tests/test_tender_draft_v4.py:251`: `"never add" not in added.lower().replace("never add a purpose", "")` is hard to
   read. If it means "rule C appears exactly once", write `added.count("Never add a purpose, mechanism or scope") == 1`.
4. Rule A is about 60 words, which stretches "short". Consider cutting "in the same answer" (rule 2 of v2 already puts the
   marker in the answer).
5. Pre-register the v5 freeze rule in NEXT/EVAL before the live run, the same way T-323 did, comparing v5 against v2 on both
   repeats. The T-323 result shows v2 already marks 6/6 partial traps, so the bar for v5 is "no worse on markers, better on
   sub-parts/scope fidelity".
6. T-324-build.md reports 57 passed for two files. With test_tender_l4.py added it is 84 passed and 1 skipped (above).

## Verdict

CHANGES. Fix C1 (the scope-trigger wording in rule A) before the sealed T-324 run. Everything else passes: v2 path and SHA
unchanged, freeze check clean, v5 inactive, no self-check, no held-out leak, tune_v4 accepts v5 with phase, group and cap unchanged.
