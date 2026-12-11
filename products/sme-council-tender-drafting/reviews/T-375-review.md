CHANGES

# T-375 review: coordinated subjects need every head backed (commit ad463e7f, branch head ad6b12d5)

## Summary

The fix closes the invented holes it targets, and the `_mult_backed` change only adds blocks (it is an extra AND). But `_coord_heads` splits on every `and` before the verb, so ordinary compound noun phrases ("Health and safety training hours", "Repairs and maintenance spend", "Waste and recycling collections", "Staff in sales and marketing") become separate subjects, and each piece must have its own backed row. Honest claims that export on main now block. In fresh realistic tender wording, 9 of 17 honest probes flip from export to block, on raw, flat and production paths. Council tenders use these phrases all the time, so the demo cost is too high. There is a one-line fix (below) that keeps every invented block and restores all 9 honest exports.

## Evidence

Main = `git archive main` backend. Branch = worktree. Each probe is run raw / flat / `apply_rules` (production).

**Previous probes, main vs branch** (`reviews/T-366c-probe*.py`)
- T-366c-probe (90 cases): invented r01 and r10 go from export to block. Invented block to export: 0. Honest export to block: 0.
- T-366c-probe2 (36 cases): no changes. The l12/l14 SB2 twins still fail closed, as the build notes say.
- T-366c-probe3 (19 cases): invented v01, v04, v05, v06 and v07 go from export to block. q08 (honest) goes from block to export on the raw path only. v02/v03 are unchanged. Invented block to export: 0.
- These match the builder's claims in T-375-build.md.

**New probes** (`reviews/T-375-probe.py`: 17 HON, 16 INV)
- **Honest export to block (regression), 9:**
  - h07 "Following the 2021 contract award, turnover and headcount doubled": the leading adjunct becomes a conjunct ("contract award").
  - h08 "Health and safety training hours doubled": one row, labelled the same.
  - h09 "Repairs and maintenance spend doubled": one row.
  - h10 "Waste and recycling collections doubled": one row.
  - h11 "Staff and volunteers doubled": one combined row.
  - h12 "Staff in sales and marketing doubled": row Staff. This is the cost the builder already noted.
  - h13 "Our staff, including apprentices and trainees, doubled": the split on `and` breaks the `including` adjunct, so "trainees" needs its own row.
  - h14 "Revenue from cleaning and grounds contracts doubled": row Revenue.
  - h17 "Bed and breakfast bookings doubled": one row.
- **Honest exports kept (both heads backed), all export on raw and production:** h01 "Both our turnover and our headcount", h03, h04 "as well as", h05 (three heads), h06 "Since 2021, ...", h16. h15 "£1,200,000" (commas in a number) is unchanged versus main.
- **Invented export to block (gain), 7:** i01, i02, i03, i10 "have both doubled", i14 "alike", and i15 (tripled).
- **Invented that still export on branch and main** (not regressions, but the class is not closed):
  - i05 "together with", i06 "along with", i08 "&", i09 "/", i11 "not only ... but also".
  - i16 "twice as many staff and volunteers": `_coord_heads` only handles verb forms.
  - Prose-only evidence: "Budget and staff doubled" against "budget doubled ..., while staff rose from 20 to 30" exports. Coordination is checked against table rows only in practice.
- **Not block-only: `allowing`/`permitting` added to `_OPEN`.** i12 "Staff, permitting volunteers, doubled" (staff doubled, volunteers did not) blocks on main and exports on branch. Read literally, the subject is Staff, which did double, so I class this as honest/ambiguous rather than a hole. "Volunteers, permitting staff growth, doubled" still blocks. This is low priority, but the build note's "block-only by construction" is not strictly true for the `_OPEN` change.

**Performance:** spans built from 50, 500 and 3000 coordinated pairs (up to 75,808 characters) take ≤0.005 s on main, branch and fix. The span is capped at CAP and the head at 200 characters. No quadratic blow-up.

**Tests:**
- `tests/test_tender_trendclaims_t375.py`: 30 tests pass. They test behaviour, with an invented/honest pair for each form.
- They have no honest compound-noun cases (one row whose label contains "and", or a prepositional list), which is why the regression went unnoticed.
- Targeted run (from app/backend, `-n 3`): `tests/test_tender_trendclaims*.py tests/test_tender_claimcheck*.py`. Result: exit 0, about 10,161 progress dots, no F or E (pytest printed no summary line; the progress bar reached 100%).

## Critical issue

`app/backend/app/tender/trendclaims.py:511-514` (`_mult_backed`) together with `_coord_heads` (481-508). Every `and`/comma piece before the verb is treated as a separate subject that needs a backed row. Honest compound noun phrases therefore block (9/17 new honest probes; 0 on main).

**Smallest fix** (prototyped in a scratch copy, not committed): enforce a conjunct only when the cited tables actually have a row for that conjunct. A conjunct with no row of its own is left to the existing single-subject check.

```python
def _mult_backed(span, d, k, ev, quote):
    if not _mult_backed_one(span, d, k, ev, quote, None):
        return False
    labels = [lab for p in ev for t in tables_of(p) for lab, _v, _r in t.rows]
    return all(_mult_backed_one(span, d, k, ev, quote, c) for c in _coord_heads(span, d, k)
               if any(_row_matches(lab, c[0]) for lab in labels))
```

Results with this fix:
- Still block-only against main.
- T-366c-probe r01/r10 and probe3 v01/v04-v07 still block.
- New probes i01/i02/i03/i10/i14/i15 still block.
- All 9 honest flips (h07-h14, h17) export again on raw/flat/production, exactly as on main.
- probe2 is unchanged.
- The 30 T-375 tests pass.

Add the honest h08-h14 cases as tests (export with one row) next to the existing honest twins.

## Suggestions (not blocking once the fix lands)

1. Separate task: add `together with`, `along with`, `&`, `/` and `not only ... but also` to the coordination markers, and handle "twice as many X and Y" (i05, i06, i08, i09, i11, i16).
2. Prose-only evidence for coordinated claims is not covered. Track it with the above.
3. Either correct the build note ("block-only by construction" does not cover the `_OPEN` change; see i12) or keep `allowing`/`permitting` in `_TRAIL` only and handle q08 another way. Low priority.
