# T-506 review: T-503 review leftovers (branch p/sme-council-tender-drafting/T-506 @ 774563a4)

**Verdict: PASS**

## Summary
The diff touches only `T-503-build.md` (the Short-Run Press note and the F2 line) and `test_quantifier_name_exemption_is_narrow`. No product code changed, and `app/` is identical to origin/main 53908355.

## Evidence
- `pytest -o addopts="" -q -p no:randomly tests/test_tender_claimcheck_t503.py` on the branch: **54 passed, 0 failed**.
- I probed with the test's own `_draft` helper and t503 evidence, on the branch (which has the same code as main after the T-503 merge) and on pre-T-503 main (`4aa97f1d^1`):

| Lead + " We hold ISO 9001 [E-1]." | pre-T-503 main | branch |
|---|---|---|
| `At All Saints and DWP,` | export | **export** |
| `At All Saints and All DWP,` | export | **BLOCK** |
| `At All DWP,` | export | BLOCK |
| `At All Saints DWP,` | BLOCK | BLOCK (other rule, so the old row proved nothing) |
| `At All Saints,` | export | export |
| `At Short-Run Press,` | export | **BLOCK** |

- **Build-note correction is accurate.** `At Short-Run Press,` exports on pre-T-503 main and blocks after T-503. The F2 line no longer lists it as exporting.
- **The new row exercises the exemption.** I changed `claimcheck.py:5146` so that any lead containing a `_QUANT_NAMES` match skips the quantifier rule (`if not _QUANT_NAMES.search(raw) and _LEAD_QUANT_WORD.search(raw):`). Under that change `test_quantifier_name_exemption_is_narrow` **fails** (1 failed, 53 passed). The old `At All Saints DWP,` row would have passed, because another rule blocks it. The positive side of the exemption is covered by the HONEST rows (`At All Saints,` and others, line 32). I reverted the change afterwards and the worktree is clean.

## Critical issues
None.

## Suggestions (low, no merge block)
- `tests/test_tender_claimcheck_t503.py:53`: the docstring of `test_funded_run_descriptors_pinned_blocked` still says "(Short-Run Press blocked on main too)". That is the same wrong claim this task corrects in the build note. Reword it to "Short-Run Press exports on pre-T-503 main and now blocks too (accepted)". Fold this into the next sme-council-tender-drafting test touch.
