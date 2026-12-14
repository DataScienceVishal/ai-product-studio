# Review: p/sme-council-tender-drafting/T-486 (head 47e4b13c)

**Verdict: CHANGES**

## Summary
T-486 fixes T-485 L1. Python's `(?i)` matching accepts the Turkish dotless and dotted i, and a dict lookup on `.lower()`/`.casefold()` of the
matched text then raised KeyError, so the whole draft went `unchecked`. The fix adds `trendclaims.unit_key()` (casefold, then map
`i̇` and `ı` to `i`) and uses it at 6 lookup sites. `_same_fig_other_role` now uses `.get` and fails closed on an unknown unit.

What I checked:
- **Fold coverage is complete.** I listed every non-ASCII code point that `re.fullmatch('(?i)<ascii letter>', ch)` accepts. There are only
  four: U+0130 and U+0131 (for i), U+212A Kelvin (for k) and U+017F long s (for s). `casefold()` already maps U+212A to `k` and U+017F to `s`,
  and `unit_key` handles the other two. So for every key used, `unit_key` covers every form the regex can match.
- **No new export path (security Q2 holds).** I ran a grid: claim units million / mıllıon / MİLLİON / MILLION, against
  source values that differ (£4m, £50m, claim £7m vs £5m) and against the same value, with source units million / m / mıllıon.
  The Turkish spellings give the same block or export result as the matching ASCII spelling in every cell. Invented values still block.
  The same-figure-in-another-role tails (`(excess £5 MİLLİON)` and the others in ODD_UNITS) block. Mapping to real units makes
  judging by value exactly as strict as it is for ASCII.
- **Targeted tests:** `tests/test_tender_claimcheck_t486.py` and `tests/test_tender_claimcheck_t298.py` both pass on the branch (xfails unchanged).
  Against main's `claimcheck.py`/`trendclaims.py`, 8 of the 9 new case inputs raise KeyError, so the tests do pin the fixed sites.

## Critical issues

### C1. Two lookup sites of the same kind are not patched and still raise KeyError (draft goes `unchecked`, the L1 self-lockout)
1. `app/backend/app/tender/claimcheck.py:176` `_word_value`: `_NUM_WORDS_VAL[x] for x in re.split(..., w.casefold())`. It is fed by
   `_SPOKEN_DEC`, `_SPOKEN_HUNDRED` and `_SPOKEN_PCT`, which are all `(?i)`. Number words containing i: five, six, eight, nine, fifty, sixty,
   thirty, eighteen and more. Probes on the branch:
   - `_spoken("Retention was fıve per cent.")` raises KeyError 'fıve'
   - `_spoken("FİVE point two per cent")` raises KeyError
   - `_spoken("sıxty-nıne per cent")` raises KeyError
   - `_spoken("eİght hundred per cent")` raises KeyError
   - End to end: `apply_rules("Retention was fıve per cent in 2025 [E-1].", ...)` raises KeyError
2. `app/backend/app/tender/trendclaims.py:275-276` `_anchor`: `n = m.group(1).casefold(); ... _WORDN[n]`. `_YEARSTO` is `(?i)` and accepts
   five/six/eight/nine.
   - `_anchor("Turnover doubled in fıve years to 2025")` raises KeyError
   - `_anchor("tripled over SİX years to 2024")` raises KeyError
   - End to end: `apply_rules("Turnover doubled in fıve years to 2025 [E-1].", ...)` raises KeyError

Why it matters: this is the exact failure T-485 L1 asked to remove. It fails closed, but one odd character locks out the whole draft.

Fix:
- Use `trendclaims.unit_key(w)` in place of `w.casefold()` in `_word_value`, and `unit_key(m.group(1))` in `_anchor`.
- Add tests for the cases above: `fıve per cent`, `FİVE point two per cent`, `doubled in fıve years to 2025`.
- Add a case for `trendclaims.py:262` that actually reaches the regex, for example `sİx times as high`. The current test uses
  `sİx times over`, which does not match `(?:as|the|more|higher|larger|greater)`, so that patched site is not exercised.

## Suggestions
- `_T_RATIO` (claimcheck.py:3768), `_COLL`/`_WORDN` (trendclaims.py:831) and `labelpairs.py:100` use `in`/`.get` guards and cannot raise.
  A Turkish `trıpled` there only loses the ratio meaning, which is acceptable. `trendparse.fig_value` matches ASCII suffixes and catches
  InvalidOperation. No other raising sites found in claimcheck, trendclaims, trendparse, labelpairs, planclaims or tailclaims.
- The test module docstring says the ODD_UNITS units are "outside _UNIT_MULT". After this change they map into it, and they block because they
  are the cited figure in another role. Reword the docstring so a later reader does not think they block because the unit is unknown.
- `unit_key` now folds number words as well as units. A name like `fold_key` would describe it better (optional).
- The 4th TURKISH_CLAIMS case does not raise on main either, so it adds little. Swap it for one of the C1 inputs.

## Tests run
- `pytest -q tests/test_tender_claimcheck_t486.py tests/test_tender_claimcheck_t298.py`: all pass (13 xfail, pre-existing).
- Ad-hoc probes as listed above. The full suite was not run (it runs separately).
