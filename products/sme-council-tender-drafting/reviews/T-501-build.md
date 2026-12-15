# T-501 build (round 2): location nouns in honest leads (F-A, F-B)

- C1: the nouns are removed from `SCAFFOLD_WORDS`, so tails like "ISO 9001 at both offices" block again. A test asserts they are not in the allowlist.
- C2: `_proper_lead` in `claimcheck.py`. A location noun is accepted only as trailing words of a leading run that starts with capitalised words. Quantifiers and possessives (all each every both many most several some few various numerous any our own) in such a run block. Digits, trailing capitalised words ("Daily", "Nationwide") and noun-only leads ("At both offices,", "On site,") block.
- C3: `tests/test_tender_claimcheck_t501.py` holds every review leak (12 tails x 3 separators, 25 leads) plus honest rows. The tail and quantifier rows would fail on HEAD 188ac07c.
- F-A comment kept. ISO/DBS-named leads still block by design. `depot(s)` stays out.
- Targeted run (t501, t500, t494*, t292b): 0 failed. Full suite not run.
