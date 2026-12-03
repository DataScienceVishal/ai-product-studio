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
