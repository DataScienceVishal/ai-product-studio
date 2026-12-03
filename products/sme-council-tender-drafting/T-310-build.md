# T-310 build note

Salvage from dropped T-308 (review C4, security M1/L1/L2).

- C4 REPRODUCED on main, in the second cap pass (uncovered/unlisted opinion sentences): `n_now` counted a listed opinion claim once
  however many times its sentence repeats. Example: 12 sentences (limit 3), a listed opinion repeated 3 times plus 2 distinct unlisted
  opinions = 5 opinion sentences, counted as 3, so all exported. The first pass (listed claims) already counted by occurrence.
- Fix (3 lines, `claimcheck.py` apply_rules): record occurrences per claim index (`opinion_occ`) and sum them in `n_now`.
  Fail-closed only: it can only turn an export into a block.
- M1/L1 NOT reproducible on main: the opinion allowlist (`_opinion_words_ok`) already refuses Cyrillic/fullwidth/Kelvin/long-s lookalikes,
  zero-width characters and circled digits (non-alpha tokens refused; letters whose casefold differs from themselves refused). NBSP
  is treated as a space by `\s`, which is harmless. Those bypasses were against T-308's rejected stance allowlist. Regression tests
  added, no normalisation code ported.
- L2 (signer ticks each opinion sentence) not done: it overlaps T-292 and is not a <30-line change.
- Not ported: closed stance allowlist, gap-frame changes.
- Tests: `tests/test_tender_claimcheck_t310.py`. With the claimcheck.py change reverted, the mixed-occurrence test fails (checked).
