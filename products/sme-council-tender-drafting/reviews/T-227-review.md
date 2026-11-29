# Review: p/sme-council-tender-drafting/T-227 (commit 91c37e0)

Reviewer: reviewer agent, 2026-11-29. Diff read with `git diff main...p/sme-council-tender-drafting/T-227`.

## Summary

The change stops `same_item`'s equal-ref rule from matching items whose kinds conflict. Before, a pass/fail row "1" and a question "1" on the same or an adjacent page matched, and `merge_items` silently dropped the later one (the A1 recall risk in T2-extract-v3-analysis.md section 4). A new helper, `_kinds_agree`, returns False only when both kinds are known and their `normalise_kind` values differ. On a re-run, stored rows now carry their kind under `row_kind`, so the ref rule sees it, but containment (which reads only `kind`) still never fires against stored rows, as intended. DESIGN.md line 157 is updated. Two tests are added.

The direction is right, and swapping a silent drop for at worst a visible duplicate is the better failure mode. One correctness gap brings in a new duplicate on a realistic path, and it is a one-line fix.

## Evidence

- `tests/test_tender_extract.py` on the branch: **89 passed** (local Postgres `tender_eval`, Azure env vars unset). The ERROR log lines in the output are expected crash-path tests.
- With main's `extract.py` put back under the branch's tests, `test_equal_ref_of_a_different_kind_is_not_merged` **fails**. So the new test does catch the bug.
- I wrote a probe script (in the scratchpad, not committed) for the issue below. It gives `False` on the branch and `True` on main and with the suggested fix.

## Critical issues

1. **`_kinds_agree` normalises without `pass_fail`, so the same row can disagree with itself.** `app/backend/app/tender/extract.py:296-299`.
   - **The bug:** a stored row's kind is written as `normalise_kind(it["kind"], it["pass_fail"])` (`extract.py:443`). A model item `kind="other", pass_fail=True` is therefore stored as `mandatory`. On a re-run the model emits the same row again as `other` with `pass_fail=True`. `_kinds_agree` compares `normalise_kind("other")`, which is `other`, with `normalise_kind("mandatory")`, which is `mandatory`. They differ, so the equal-ref rule no longer matches the row.
   - **The same gap inside one run:** two chunk-overlap copies of one row, one labelled `mandatory` and one `other` with `pass_fail=True`, both end up stored as `mandatory`, yet they no longer merge by ref. With a non-strict provider, free-text labels such as "Mandatory question" with `pass_fail=False` hit it too.
   - **Why it matters:** an edited, confirmed or removed row with a fresh proposed duplicate beside it is exactly what the re-run dedupe (T-188) exists to prevent. The fallback rule (similarity >= 0.9) only saves this when the model reproduces the text almost word for word, and T2-extract-variance.md shows wording varies between runs. The v3 prompt's "strict mandatory" and "pricing lines are `other`" rules make `other` plus `pass_fail=True` a plausible output. Main merged these cases by ref, so this is a regression this branch brings in.
   - **Probe:** a stored row `{"ref": "3", "row_kind": "mandatory"}` and a new item `{"ref": "3", "kind": "other", "pass_fail": True, ...}` with reworded text on the same page. `merge_items([it], [stored]) == []` is True on main and False on the branch.
   - **Fix:** compare the kinds the rows would be stored as:
     ```python
     return not (a and b) or normalise_kind(a, it.get("pass_fail")) == normalise_kind(b, k.get("pass_fail"))
     ```
     Stored rows have no `pass_fail` key. Their `row_kind` is already one of the four stored kinds, and `normalise_kind` leaves those unchanged when `pass_fail` is None, so nothing else changes. With this line applied locally, the probe returns True for both the re-run case and the in-run case.
   - **Test to add:** (a) `[{kind: "mandatory", ref: "3"}, {kind: "other", pass_fail: True, ref: "3", different text}]` on adjacent pages merges to one item. (b) The same item against `existing=[{ref: "3", row_kind: "mandatory"}]` returns `[]`.

## Callers checked

- **`extract.py` `_extract`, in-run (`merge_items(found)`, line 414):** the only change is that different-kind same-ref items are no longer merged. That is intended, apart from issue 1.
- **`extract.py` `_extract`, re-run (`merge_items([it], mine)`, line 436):** the stored rows now carry `row_kind`. Containment still compares `it.get("kind") != k.get("kind")`, and a stored row has no `kind`, so containment stays off against stored rows. That matches the comment. Rows with `kind` NULL in the database count as unknown and still merge by ref, which is fine.
- **`eval/run.py` `_extract` (line 221, `found += ex.merge_items(new, found)`):** `found` holds raw model dumps that carry `kind` and `pass_fail`, so the kind check applies across chunks there exactly as it does in the app. It inherits issue 1 for overlap copies labelled differently. The fix above covers it. The harness and the app still produce the same output.
- Nothing else calls `same_item` or `merge_items` (checked with grep across the product).

## Should the similarity >= 0.9 rule be kind-gated? (Recommendation: no)

Text this close on the same or an adjacent page is almost always one printed row that two overlapping chunks labelled differently. Gating it would turn those into duplicates. The real risk was a short shared ref such as "1" with completely different text, and similarity >= 0.9 cannot match that: the two texts in the new test score far below 0.9. If a future eval shows a false merge under the similarity rule (for example templated pass/fail lines that differ only in a certificate name), gate it on `_kinds_agree` (with the fix above), not on strict equality. Until then, leave it as it is.

## Suggestions (non-blocking)

- When different-kind same-ref items stay apart, both are kept. When the cause was a model labelling the same row inconsistently across chunks, that yields a visible duplicate. This is acceptable (the user can remove it), but count duplicates in the next live T2 extract eval so the trade-off is measured.
- `test_equal_ref_of_the_same_or_unknown_kind_still_merges`: the `"Question"` case passes because `normalise_kind` casefolds. A case where both sides are known, different strings, and normalise to the same kind (for example `"Pass/fail"` against `"mandatory"`) would test the normalisation more directly.
- The docstring of `_kinds_agree` is clear. Once the fix lands, add "as stored (pass_fail applied)" to it.
- DESIGN.md wording is accurate. After the fix, "kinds agree" means "as stored", which is a nit.

VERDICT: CHANGES

Required before merge:
1. `extract.py:299`: pass each side's `pass_fail` to `normalise_kind` in `_kinds_agree` (issue 1).
2. Add the two tests listed under issue 1: the same row labelled `mandatory` and `other` with `pass_fail=True` still merges by ref, in-run and against a stored `row_kind="mandatory"`.

## Re-review 2026-11-29: delta 91c37e0..a07cc96

The delta is `extract.py` `_kinds_agree` plus one new test. I did not review the rest of a07cc96, because it only adds this review file.

- **Fix:** `_kinds_agree` now returns `normalise_kind(a, it.get("pass_fail")) == normalise_kind(b, k.get("pass_fail"))`. This is the same call the write path uses (`extract.py`, the `kind = normalise_kind(...)` line in `_extract`). Stored rows have no `pass_fail` key. Their `row_kind` is already one of the four stored kinds, and `normalise_kind` leaves those unchanged when `pass_fail` is None. A `question` with `pass_fail=True` still normalises to `question` (an exact enum value wins), so the original fix still keeps a question "1" and a pass/fail row "1" apart.
- **Probe re-run on a07cc96:** the re-run case (a stored `row_kind="mandatory"` against an item labelled `other` with `pass_fail=True`, reworded text) now merges. The in-run case (one item labelled `mandatory`, the other `other` with `pass_fail=True`, same ref, adjacent pages) now merges too.
- **Tests:** `tests/test_tender_extract.py` gives **90 passed** (local Postgres, Azure env vars unset). The new `test_equal_ref_kind_check_uses_pass_fail_like_the_write_path` **fails** when run against 91c37e0's `extract.py`, so it guards the fix. It covers both the in-run case and the stored-row case. Its texts are far below 0.9 similarity and contain no shared text of 25 or more characters, so only the ref rule can make it pass. The earlier different-kind test still passes.
- **Callers:** nothing else changed. `eval/run.py` `_extract` passes the model dumps, which include `pass_fail`, so the harness and the app still produce the same output.
- **Open suggestions (still non-blocking):** count duplicates in the next live T2 extract eval. The similarity rule stays un-gated.

Issue 1 and both required items are resolved.

VERDICT: PASS
