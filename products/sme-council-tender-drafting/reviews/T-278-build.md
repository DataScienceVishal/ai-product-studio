# T-278 build note (T-277 review suggestions 1, 2, 4, 5)

Code: `app/backend/app/tender/claimcheck.py`. Tests: `app/backend/tests/test_tender_claimcheck_t278.py` (34 tests, 11 fail on the pre-change file).
Suggestion 3 (weak nouns after `,`, `and`, `/`, `[...]`) is out of scope (T-279).

## What changed
1. **`_post_cite_tail` is linear.** Cite ends are found with `bisect` over token starts (was a rescan per cite). A cite that sits inside a group
   already examined is skipped when its opener kind equals the enclosing group's kind, or the enclosing group was itself nested. An unclosed
   "(" is therefore scanned to the sentence end once.
2. **Covered tokens are dropped, the remainder is tested** (was: one covered token skipped the whole group). When tokens were dropped the reason
   is the remaining words joined; otherwise it is the original text span.
4. **`24/7/365`, `24-7-52` (and `/52`, `/365` in any dash/spacing form) are exempt from the date lookahead**, so the reason names the clause
   ("No claim covered part of this sentence: "24/7/365"") for the inline form. Dates (`24-7-2026`, `24/7/26`, `24/7/3652`, `24/7 2026`) still do not match.
   In the heading layout `Staffing - 24/7/365 cover` the block still comes from the figure trigger, exactly as for plain `24/7` on main.
5. **`_NOT_DATE`** holds the lookahead; all five uses reference it.

## Timings (`apply_rules`, `<claimed> + " [E-1] (" * n + "x."`)
| Size | Before | After |
|---|---|---|
| 16 k chars | 0.216 s | 0.014 s |
| 32 k chars | 0.87 s | 0.027 s |
| 64 k chars | 3.69 s | 0.053 s |

The tests assert < 1 s at ~64k chars for four shapes (`[E-1] (`, `[E-1]; (`, `; [E-1] (`, `[E-1] ( [E-1];`) plus an unclosed chain ending in `service credits.` (still blocks).

## Honest-change disclosures
- **Deeply nested alternation** (three or more levels of "(" inside ";" inside "(" ...), each opened right after a cite: the inner group is no longer
  re-tested on its own with `_VL_STRONG` vs `_VL_STRONG_IN`; only its enclosing group's text is tested. Only a unit that differs between the two
  regexes (e.g. "weeks") could be affected. No existing test covers it, and none changed. This is the one way a previously blocked input could now pass.
- Dropping covered tokens makes the group stricter (more blocks), never looser. Honest tails from the T-277 review all still pass (tests).
- A process slip: another run on the shared working tree committed my in-progress `claimcheck.py` edit inside `94e72b26 board: add T-279 ...`.
  I did not rewrite history. The code change is in that commit; the tests and this note are in later commits.

## Suite
From `app/backend`, venv from requirements-dev, local Postgres 16, `python -m pytest -o addopts= -q -p no:cacheprovider -rsx tests`, run on the exact
code tree (only this note was added afterwards): **4650 passed, 1 skipped, 8 xfailed, 0 failed** (679 s). T-277 baseline 4616; +34 new.
