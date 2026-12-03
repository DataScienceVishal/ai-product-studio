# T-302 build note: a signed table cell fails closed

**Bug (pre-existing on main, T-293d re-check 8, r8 65-66):** a table cell of `-30`, `− 30`, `– 30`, `+30` backed an unsigned claim figure
"employs 30 staff". Two paths ignored the sign: `_bare_cell`'s optional `-/−/–` prefix, and the digit-only figure tests
(`figures_in` on the quote, the isolated-cell rule in `_counts_ok_in` / `_figures_supported`).

**Change (`app/backend/app/tender/claimcheck.py`)**
- `_SIGN` = ASCII hyphen, Unicode minus, en dash, em dash, plus. `_claim_signed(m)`: the claim figure carries its own sign (after start,
  space or "(": `-30`, `(-30)`, `minus 30`; `12-30` is a range, so unsigned). `_signed_cell(text, m)`: the figure is a whole cell with a sign before or after it (spaces allowed).
- `_bare_cell`: a signed cell matches only a signed claim figure (as on main); an unsigned claim needs an unsigned cell.
- `_figures_supported` / `_counts_ok_in`: a signed whole-cell scope figure does not back an unsigned claim figure.
- `figures_supported`: new `_signed_cells_only` guard. An unsigned claim figure that the source holds only as signed whole cells fails.
- Documented choice: a claim that itself says `-30`, `−30`, `–30` or `minus 30` still matches a `-30` cell (as on main). Trailing signs ("30-") count as signed.

**Tests:** `app/backend/tests/test_tender_claimcheck_t302.py` (41 tests): 5 signs x 4 placements (with and without space, leading and trailing)
block, in first-cell and percent cells, end to end with a whole-table quote and a REF code, plain `30` still matches, signed claims still match, range not signed.
With `claimcheck.py` reverted to the base: 25 failed, 8 passed (the signed-cell tests fail). With the fix: 41 passed.

**Counts**
- claimcheck t244 + t302: 68 passed, 1 xfailed (before the end-to-end additions); t302 alone 41 passed.
- Full product suite (`/usr/bin/python3 -m pytest -q -n 4 -o addopts=""` in `app/backend`, head 18ce7bf5): **8173 passed, 1 skipped, 16 xfailed, 0 failed**
  (base a644304d has 41 fewer tests; the older 8197 figure was on another head).

**T-293d attack scripts** (`reviews/T-293d-attack*.py`, offline, run against origin/main a644304d and this branch): r0 to r10 identical on every INV and HON row,
**0 invented-claim flips to export**. 9 rows flip from export to block, all NOREF controls of the signed-cell rows (r8 166-169, r9 42, 53, 54, 59, 60): the hole closed.
Note: on main the REF-code variants (r8 65-68) blocked only by accident, via the weak-bare-cell path; the new guard keeps them blocked on purpose.

## Review fix (C1): spaced dash is punctuation

`_claim_signed` now needs a symbol sign that touches the digits (`-30`, `(-30)`, `Week −30`); `minus 30` still counts. `12 - 30`, `12 – 30`, `Eastvale — 30 staff` and `of - 30` are unsigned, so a signed cell no longer backs them.
Cell side unchanged (a spaced cell sign still marks the cell signed); any signed cell never backs an unsigned claim figure.
Tests: +41 in `tests/test_tender_claimcheck_t302.py` (now 82). With `claimcheck.py` reverted: 17 failed, 65 passed. With the fix: 82 passed.
Probe `reviews/T-302-probe.py` (116 rows, main f2e5eb7c vs branch): 0 invented rows export on the branch and block on main; 58 invented rows now blocked (gains, includes all 24 spaced-dash rows); 4 honest over-blocks.
Attack scripts r0-r10: 0 block-to-export flips (r8 4, r9 5 export-to-block NOREF controls).
Accepted over-blocks (fail closed, documented, not fixed): `30+` / `over 30` against `| 30+ |`, `rose by 30` against `| +30 |`, `fell by 30` against `| -30 |`.
Opening them (trailing + as "at least", change words matching signs) needs claim-wording logic and risks letting signed cells back unsigned figures; left for a follow-up.
Still exporting on main and branch (out of scope, reviewer S2/S3): `±30` and `(30)` cells, `-£30` / `£-30` cells vs an unsigned figure.
