
## Round 2 (tailclaims fixes for the reviewer's CHANGES)
- `_BREAK`: a comma between digits ("1,420") is not a clause break.
- "up from" / "down from" in a tail is the earlier figure, not a second metric. A second trend word also passes when its 5-letter stem is in the quote ("expanded" vs "expanding").
- `while`, `also`, `too`, `as well`, `due to`, `in line with` are no longer triggers. They block only when the same tail holds a number the quote lacks; a moving second metric is still caught by the trend-word check.
- Spelled counts two..ninety pass when the digit form is in the quote; `per cent`/`percent` passes when the quote has `%`; `thousand/million/billion` pass when the quote has `000`, `k`, `m` or `bn`. `one` is no longer a trigger.
- Citation tags such as `[E-1]` are stripped before scanning (they otherwise looked like an unbacked number).
- Tests: `eval/probes/T-352-dev/probes.py` gained 18 rows (11 honest, raw+flat; 7 invented must-block); `tests/test_tender_claimcheck_t352.py` gained a parametrised unit test (16 cases, raw+flat) and a comma test. Sealed set not opened.
- Not fixed on purpose: W5 ("half of them", derived) and W14/W6 (unbacked "will keep") still block; both are defensible blocks. The reviewer's "up from"/thousands-comma honest rows are also blocked by main's own rules end to end, so they are asserted at tail-module level only.
- Also (found by tests/test_tender_claimcheck_t344.py, which slice 1 had broken: 3 honest rows failed on 422f73c0): a second trend word in a tail passes when the tail has numbers and all of them are in the quote. "while costs were cut" with no figure, or with a figure not in the quote, still blocks.
