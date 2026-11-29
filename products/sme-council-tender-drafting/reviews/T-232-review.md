
## Re-review (head af72ddf, 2026-11-29)

**Verdict: PASS.**

Since 8553e61 the branch changes only the test file, `reviews/T-232-probes.md`, NEXT.md and this review. App code, prompts, EVAL.md and `eval/keys/FROZEN.sha256` are still untouched.

Evidence (python3.13, Postgres 16, Azure env unset):
- `pytest -q -o addopts="" tests/test_tender_claimcheck_t232.py` gives **4 passed, 11 xfailed**.
- With `--runxfail`, all 11 fail with `AssertionError`. None fails on a fixture or import error.

Each finding:
- **C1, fixed.** S11 now cites `[E-6]` and S19 now cites `[E-5]`, matching `E4.jsonl`. Each uses an excerpt of library passages 6 and 5. I checked that every sentence in the excerpts is word for word in `library_passages.json`; only whole sentences in between were left out. The S19 quote is the non-negated "This policy is written in the style of ISO 14001", which is the hard case. ACC is now labelled an excerpt.
- **C2, fixed.** Probe-table row 1 now keys the rule on span polarity. It covers negation in prose and in list lines, treats "X-style" and "in the style of X" as not asserting a certification, names rules 2 and 3 with the `figures_supported` short-circuit, and requires that an honest negative claim still passes.
- **C3, fixed.** Probe 5a now asserts 3 sentences with cite ids `[[4],[8],[3]]`. I patched `split_sentences` with the recommended regex, `(?<=[.!?])\s+|(?<=[.!?])(?=\[E-)`. It returns `['We audit monthly. [E-4]', 'We train staff yearly. [E-8]', 'We hold CHAS. [E-3]']`, which satisfies the new assertion, so the recommended fix would now flip the probe as intended.
- **C4, fixed.** All 7 xfail markers have `raises=AssertionError` (one marker covers the 5 parametrised cases).
- **Suggestions 1 to 5, done.** Probe 3a is renamed and its docstring corrected. The note about S25's second cite E-11 is added. There is a new strict xfail probe 5d for the cite-borrowing route in `sentence_spans`: it fails on `len(sentence_spans) == 2` today and would be blocked by rule 5 once the split is fixed. The route (c) fix now uses the split-list design with a false-flag measurement. The row-scoped wording uses `| |`.
- **Suggestion 6, partly done.** The doubled "Counts" text is fixed in both files. One nit remains: the Suite section of `T-232-probes.md` still says "10 xfailed", while NEXT.md and the actual run say 11. This is cosmetic and does not block. Fix it in the next edit.
