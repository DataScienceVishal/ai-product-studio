# Review: p/sme-council-tender-drafting/T-482 (head 9987aebd)

Reviewer run, 2026-12-14. Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-482` (3 files: gate.py +14/-2, test_tender_gate.py +7, T-482-build.md new).

**Verdict: PASS**

## Summary

Fixes B-481-1 (reviews/T-481-qa.md). When a pack is in `drafting`, there is at least one confirmed question, and every question has a latest draft, `export_allowed` now gives the `pack_not_ready` reason the text "The answers changed or the last claim check did not pass. Wait for any redraft to finish, fix the flagged claims, then check the claims again before exporting." The reason code does not change. If any draft is missing, or there are no questions, the old "Drafting is still running..." text stays.

## Evidence

- **Fails closed, codes unchanged.** I compared main's `gate.py` with the branch's `gate.py` in a script (`scratchpad/cmp482.py`). It covered every value of the `build()` flags from tests/test_tender_gate.py (unconfirmed handled through statuses), three requirement variants (as built, mandatory-only with no questions, empty), and 10 pack statuses: uploaded, extracting, review, drafting, checking, ready, signed, exported, an unknown status, and "". That is 614,400 cases. For every case:
  - the `ok` boolean was the same;
  - the ordered list of reason codes was the same, so no reason was dropped or added and the order did not change;
  - the only text that differed was `pack_not_ready` for status `drafting` (10,240 cases).
- **not_confirmed path unchanged.** `not_confirmed` is still added first. The new `if ... BEFORE_CONFIRM: pass` branch stops `pack_not_ready` from being added for those statuses, just as main's `elif` did. `pack_not_ready` is still added before any per-question reason.
- **Tests.** `tests/test_tender_gate.py` gives 9 passed, run from a `git archive` copy of the branch with the project venv. The full suite was not run by me (the Studio Lead is running it).
- **Nothing depends on the old string.** A grep of the whole product tree on the branch finds "Drafting is still running" only in gate.py `_NOT_READY_TEXT` and in the moved test assertion. `frontend/src/pages/tender.test.tsx:1116` matches `/still running/` on `check-hint`. That hint comes from the frontend's own task status, not from the gate's reasons, so it is not affected. `app/tests` has no match.
- **The wording is true for every way a pack reaches `drafting` with all drafts present:**
  - `draft.reopen_pack` (an edit, a new or changed requirement, or removed evidence after `ready`): "The answers changed" is true. For removed evidence the gate also gives `evidence_removed`.
  - `claimcheck.finish_check` (~5631, check finished with flags) and `claimcheck.reset_pack_after_exhausted` (a dead check task goes through `finish_check`): "the last claim check did not pass" is true.
  - `draft.reset_pack_after_exhausted` (a dead draft task, `checking` to `drafting`): if every draft exists, "check the claims again" is the right action.
  - A redraft running over existing drafts (the draft handler saves a version, then `reopen_pack`): "Wait for any redraft to finish" covers this.
  - A first draft still running has missing drafts, so it gets the old text, which is correct.

## Critical issues

None.

## Suggestions (not blocking)

1. **Two more ways into `drafting` that the new text describes only loosely.** `routes/tender.py:866` `_refresh_pack_status` (an attestation is withdrawn) and `routes/tender.py:998` (reopen after sign-off with a blocked claim) also reach `drafting` with every draft present. In both, the check itself passed and an attestation changed. The advice still leads to the right action, and `claims_blocked` sits next to it to say which question, so this is acceptable. If the wording is revised again, "or a claim is no longer supported" would cover these cases exactly.
2. **Re-confirming a checklist with unchanged drafts.** `routes/tender.py:491-499` lets a pack in `drafting` be confirmed again. If every question already has a checked draft, the only reason left is `pack_not_ready` (plus sign-off reasons), and the text says "fix the flagged claims" when no claims are flagged. "Check the claims again" is still the correct next step, so this is cosmetic.
3. **Readability (gate.py:200-211).** The status test `pack.status in PACK_STATES_BEFORE_CONFIRM` now appears twice, once with a bare `pass` branch. Computing `questions` and `latest` before a single if/elif would remove the duplicate. The behaviour is identical.
4. **T-482-build.md misquotes the reason text.** Its quoted reason text includes "(Wording widened by the Studio Lead: ...)" inside the quotation marks. That parenthesis is not in the code. Move it outside the quote so the note matches the code.
