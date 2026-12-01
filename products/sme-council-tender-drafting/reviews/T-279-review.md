# T-279 review: weak-noun tails after ",", "and", "/", "[...]" following a cite

Branch `p/sme-council-tender-drafting/T-279` @ df21962c vs origin/main. Reviewer: opus.

## Verdict: PASS

## Summary
`_sep_tail` (new, `claimcheck.py` ~L1381) is called once per cite from `_post_cite_tail`. After a cite whose gap holds `,` `/` `[` `&`
(or whose next token is `and`/`or`/`&`), it takes the tokens up to the next cite start (or sentence end), stops at `; ( ) : \n`, drops
covered words, `and`/`or` and dashes, and tests the rest with `_VL_STRONG`, `_HEAD_VERBLESS` and `_COMMIT_CLAUSE`, the same test as the
T-277 "(...)" groups. `_VL_UNITS` / `_VL_UNITS_IN` now feed `_HEAD_VERBLESS`, `_VL_STRONG`, `_VL_STRONG_IN`. The second T-280 invariant
comment now names the real danger (an enclosing "(" group scanned with `_VL_STRONG_IN` swallowing a ";" group); I checked it against the
group loop (`strong = _VL_STRONG_IN if kind == "(" else _VL_STRONG`) and it is correct.

## Evidence
- Claimcheck suites `tests/test_tender_claimcheck_t27*.py tests/test_tender_claimcheck_t28*.py` on the branch: **2090 passed, 6 xfailed**.
- Full suite (`python -m pytest -o addopts= -q -p no:cacheprovider -x tests`, app/backend): **4701 passed, 1 skipped, 8 xfailed, 0 failed** (909 s). This matches the build note.
- Tests fail without the fix: `test_tender_claimcheck_t279.py` copied onto an origin/main worktree gives **11 failed, 17 passed**. All 9 new
  separator cases fail on main (`, weekend rates`, `and service credits`, `/ weekend rates`, `[weekend rates]`, `, and ...`,
  `[E-2], ...`, `[E-2] and ...`, `,weekend`, `[ weekend rates ]`), plus the `_sep_tail` and `_VL_UNITS` unit tests. The other 5 block
  cases (`& price freeze`, `ten weeks`, `penalty-free cancellation`, `fees: none`, `/ 24/7 cover`) already blocked on main; they are
  regression guards. That is fine, but the build note does not say so.
- Honest prose, main vs branch, 58 probes of my own: no new block on honest wording. New blocks only where a commercial noun follows
  the separator (`, emergency cleans`, `, and/or weekend rates`, `, but service credits`, `, 'weekend rates'`, `, our weekend rates`,
  `‘and’ weekend rates`, `/ [E-2] / weekend rates`, `[E-2] and service credits`, `, and our rates are competitive`). All are
  uncovered commercial claims, so blocking them is right. Still passing: `[E-1], [E-2], [E-3].`, `[E-1] & [E-2].`, `[E-1] or [E-2].`,
  `[E-1]/[E-2].`, `, or equivalent.`, `, as required.`, `, and in Leeds.`, `, and day-to-day supervision.`, `and annual refreshers.`
  `[GAP: ...]` / `[NEEDS INPUT: ...]` after a cite behaves exactly as on main.
- Linear time and ReDoS: each cite's segment is `toks[j:next_cite)`, so segments do not overlap and the total walk is O(tokens). No new
  regex; the existing regexes run on token-joined text with no nested quantifiers. My adversarial timings: 5,000 `[E-1], word`
  repeats 0.09 s; 3,000 unclosed `[E-1] (` 0.04 s; 4,000 `[E-1], weekend` 0.04 s; one cite plus 30k `a ` 0.22 s; one cite plus 20k
  `ten ` 0.21 s. The per-token `covered` check is O(len(covered)), the same cost the T-277 group code already pays.

## Critical issues
None.

## Suggestions (non-blocking; good candidates for a follow-up task)
1. **Separators that still let a weak noun through** (same as main, outside this task's scope): `[E-1] | weekend rates.`,
   `[E-1] -- weekend rates.`, `[E-1] + weekend rates.`, `[E-1] with weekend rates.`, `[E-1] but weekend rates.`,
   `[E-1] then weekend rates.`, `[E-1] {weekend rates}.`, and the bare case `[E-1] weekend rates.` / `[E-1], [E-2] weekend rates.`
   (no separator after the last cite, so it goes to the run logic, which passes two-word runs). A model can produce the bare
   form. One fix covers them all: run the `_sep_tail` test on any non-empty uncovered tail after a cite, and rely on the honest-tail
   guards (`see Appendix C`, `as required`) already proven here. Measure the change with the builder's 2,092-draft grid first.
2. **The pin test is weaker.** `test_tender_claimcheck_t280.py::_vl_strong_units` used to parse the compiled `_VL_STRONG` pattern; it now
   returns `cc._VL_UNITS`. If someone later adds a unit to `_VL_STRONG` without adding it to `_VL_UNITS`, both the t280 and t279 tests
   still pass. Add a check that the unit group at the end of `_VL_STRONG.pattern` equals `"(?:" + _VL_UNITS + ")"`, or keep the old
   regex parse as a second assertion.
3. `_VL_UNITS_IN` repeats the list by hand. Derive it instead:
   `"|".join(u for u in _VL_UNITS.split("|") if u not in ("week", "month", "year"))`. The t279 test already pins the three exclusions.
4. Reason text: `_sep_tail` returns the token-joined `txt` (the draft's punctuation and quotes are lost), while the group path returns the draft
   slice when nothing is covered. Copy the group path (`draft[rest[0][1]:rest[-1][2]]` when `len(rest) == len(seg)`) so the
   reviewer-facing reason quotes the draft exactly.
5. `rest` drops `and`/`or` but not `&`. Harmless today (`&` alone matches nothing), but add it to the drop set for consistency.
6. The build note should say that 5 of the 14 block cases already blocked on main.
