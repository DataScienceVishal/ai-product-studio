Verdict: PASS

# T-465 review: disclosure "Question" cell falls back to the question text

Branch `p/sme-council-tender-drafting/T-465`, reviewed head `5c799577`, diffed against `origin/main`. Two files changed, +22/-3.

## Summary

The new `_question_label(r)` in `app/tender/export.py:150-152` now builds both the body heading (`render`, line 209) and the disclosure table's first cell (`_disclosure`, line 170). It fixes finding 1 in `T-313b-review.md`: a question with no ref used to get a blank "Question" cell.

## Checks

- **Body heading unchanged (no regression).** On main the heading was `clean(f"{head}{r.text}"[:300])`, where `head = f"{r.ref}  " if r.ref else ""`. The branch uses `clean((f"{r.ref}  {r.text}" if r.ref else r.text)[:300])`. These give the same string for every input. With a ref, both produce `ref + two spaces + text` and then cut to 300. Without a ref (`""`, the column is `NOT NULL default ""`), both produce `text[:300]`. The truncation happens before `clean` in both versions.
- **XML escaping.** `clean()` strips characters that XML 1.0 forbids (C0 controls, U+FFFE/FFFF, lone surrogates). python-docx escapes `& < >` through lxml when it sets `cell.text` and the heading text. No raw XML is built, so injection is not possible.
- **Truncation.** It cuts to 300 code points, the same cap the heading already used. The cut has no ellipsis and can split a word or a base character from its combining mark. That is cosmetic, and the same as main.
- **`r` is None** (the attestation's draft has no matching requirement). It still returns `""`, the same as main.
- **The test covers the empty-ref case.** `test_disclosure_question_cell_falls_back_to_the_text_for_a_ref_less_question` sets `ref = ""`, attests, signs off, exports, then checks that the disclosure cell equals `text[:300]` and that a body paragraph has the same wording.
  - **Mutation check.** I put main's `export.py` into the worktree and ran the new test. It fails with `AssertionError: assert '' == 'Describe you...m 300 words).'`. With the branch code restored it passes. The test checks real behaviour.

## Test evidence

`pytest -q -o addopts="" -p no:cacheprovider tests/test_tender_t313b.py tests/test_tender_t312.py` gave **117 passed, 1 warning in 74.72s**. I ran it serially in a detached worktree against `tender_test`, with no DB interference. I did not run the full suite; the lead is running it.

## Critical issues

None.

## Suggestions (non-blocking)

1. **The cell changed for questions that have a ref.** It used to show only `Q3`. It now shows `Q3  <question text>`, up to 300 characters, in a 4-column table. This is consistent with the heading and arguably clearer, but it widens the table. If the table looks too crowded in Word, use `r.ref or r.text[:300]` for the cell only, as T-313b suggested.
2. **No test pins the cell for a question with a ref.** `test_tender_t312.py:156` asserts `cells[1:]` only. Add one assertion such as `cells[0].text.startswith(ref)`.
3. **No test covers truncation.** The fixture text is under 300 characters. A cheap unit test could call `_question_label` with a 400-character text, with and without a ref.
4. **Missing type hint.** `_question_label(r)` has no parameter type. Use `Requirement`.
