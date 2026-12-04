# T-324 build: draft:v5 (inactive)

## What changed
- `app/backend/app/tender/draft.py`: added `_V5_RULES`, `DRAFT_V5_SYSTEM`, `DRAFT_SPEC_V5` ("draft", "v5") and registered "v5" in `DRAFT_SPECS`. `DRAFT_SPEC` is still v2 (inactive); v1-v4 texts and the v2 SHA are untouched.
- v5 = v2 system text verbatim, with the block below inserted just before the "Return JSON:" instruction. No self-check block. No quoted example phrases at all.
- `eval/tune_v4.py`: `--spec` choices now `v2, v4, v5` (docstring updated). Phase T9, group tuning_v4 and the cap are unchanged.
- `app/backend/tests/test_tender_draft_v4.py`: 7 new tests (v5 registered/inactive and v2 SHA unchanged, v2 text verbatim plus rules A-C, no self-check, no held-out wording, example phrases absent from evidence, tune_v4 accepts v5 and rejects v6).

## Added rule text
```
Three further rules.
A. If the question asks for wider scope than the cited passage supports (all, every, 100%, a larger distance, a longer period or more years, a broader category), state what the passage does support AND add a [NEEDS FIRM INPUT: ...] marker naming the gap, in the same answer. The cited narrower figure never replaces the marker.
B. Answer every sub-part of the question, or mark it with [NEEDS FIRM INPUT: ...].
C. Never add a purpose, mechanism or scope that the passage does not state.
```

## Tests
`cd app/backend && PYTHONPATH=../.. /usr/bin/python3 -m pytest -q -o addopts="" tests/test_tender_draft_v4.py tests/test_tender_tune_v2.py`
Result: 57 passed in 14.89s. No live model call made.
