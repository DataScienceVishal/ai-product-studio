# Review: p/sme-council-tender-drafting/T-256 (head e27889fd)

Task: fix BH-1..BH-4 (reviews/T-249-bug-hunt.md) and T-253 L1 (bound citation ids, reviews/T-248-security.md).
Diff: `git diff origin/main...origin/p/sme-council-tender-drafting/T-256` (6 files, +93/-8).

## Verdict: CHANGES

The four 500s are fixed and the regression tests are real. But the change to `cite.mentioned_ids` weakens the export
gate. It is the only thing that blocked a well-formed oversize citation in a sentence with no fact triggers. I reproduced
an end-to-end export of a signed pack that still contains `[E-2147483648]`.

## Tests run

- `pytest -q -o addopts="" tests/test_tender_bughunt_t249.py tests/test_tender_cite.py tests/test_tender_gate.py tests/test_tender_t199.py tests/test_tender_score_t229.py`
  gave **134 passed** (Postgres rv256_test, AZURE_OPENAI_* unset).
- The xfail(strict) markers from ece9713e were removed. The original assertions are unchanged, except that BH-4 now
  asserts `len == 4000` where it used to assert `> 4000`. That is the correct flip.
- Probes were written in the scratchpad and deleted afterwards. Nothing was committed.

## Critical

### C1. The export gate no longer fails closed for oversize citation ids (cite.py:51)

`mentioned_ids` now drops every `E-<n>` with n > MAX_ID:

```python
return {int(n) for n in _ANY.findall(text) if int(n) <= MAX_ID} | set(cited_ids(text))
```

- **Where it is used:** only `gate.py:117`, which compares Python sets against `live`. No SQL and no int32 column ever
  sees these values. `_ANY` is already capped at 12 digits, so `int()` is safe. The filter protects nothing.
- **What it removes:** the gate's "any `E-<digits>` token that is not live blocks export" guarantee from T-229 C1.
- **What the claim check still catches:** a sentence whose oversize citation is the only citation. `cited_ids` drops the
  id, so the sentence counts as uncited, but rule 6 only flags it when `fact_triggers` fires. `CITE` brackets are blanked
  before triggers are counted (claimcheck.py:1150), so a well-formed `[E-2147483648]` in a sentence with no digits or
  capitalised names produces no claim at all.

**Evidence 1 (pure gate).** Probe: `tests/test_tender_cite.py::gate_result` with
`"Our teams are trained {form}. Our staff are friendly."` and live = {3, 4}.

| form | origin/main | branch |
|---|---|---|
| `[E-2147483648]` | blocked | **allowed** |
| `[E-99999999999, junk]` | blocked | **allowed** |
| `[E-3, E-99999999999]` | blocked | **allowed** |
| `E-2147483648` | blocked | **allowed** |
| `[E-3, E-99999999999999999999]` | blocked | **allowed** |
| `[E-3, 2147483648]` | blocked | **allowed** |

Main: 6 passed (all blocked). Branch: 6 failed with `codes == set()`.

**Evidence 2 (end to end, HTTP).** Steps:
1. `confirmed_pack`, then `draft_now`.
2. `PUT /draft` with the draft text plus `" Our staff are friendly [E-2147483648]."`.
3. Claim check with a judge that returns no claim for the opinion sentence (realistic for a pure opinion).
4. Sign-off, then export.

Result: pack `ready`, sign-off 201, **export 200, and the Word body contains `[E-2147483648]`**. The same flow with
`[E-999]` gives sign-off 409 / export 409. The `citation_outside_set` flag is set, but nothing gates on flags.

On main this state was unreachable only because the PUT returned 500. The fix turned the crash into a silent
pass-through, not into fail-closed.

`tests/test_tender_bughunt_t249.py:62` (`mentioned_ids("[E-99999999999999999999] [E-5]") == {5}`) locks in the regression.

**Fix (either one):**
- (a) Revert the filter in `mentioned_ids`: `{int(n) for n in _ANY.findall(text)} | set(cited_ids(text))`. The gate then
  reports the id as `evidence_removed` and blocks. This is the smallest change and is safe, because the value is never
  used in SQL.
- (b) Keep the filter, but add a gate reason driven by `_cite.has_unusable_ids(d.text)`, or by any `_ANY` token above
  MAX_ID, for example `bad_citation: question X cites E-n, which is not a valid evidence number`. Note that
  `has_unusable_ids` only sees well-formed brackets, so (b) must also cover malformed and bare tokens.

Then:
- Flip line 62 of the test to expect the oversize id to be present (for a), or add the new reason (for b).
- Add the six forms above as gate tests next to `test_gate_blocks_malformed_or_nested_brackets_with_an_unknown_id`
  (test_tender_cite.py:137).
- Add one end-to-end test: a pack with an opinion sentence citing `[E-2147483648]` cannot be signed or exported.

## Checked and fine

- **(a) int32 sinks.**
  - `cited_ids` (cite.py:34) checks `len(n) <= 12` before `int()`, so a 5,000-digit id never hits Python's int limit, and
    it drops values above MAX_ID.
  - `analyse`, and through it `cited_ids`/`outside_ids` in `ARRAY(Integer)`, `export.load_rows` (the `display_no.in_`
    query) and claimcheck `live_passages` all go through `cited_ids`, so all are bounded.
  - Model-supplied `ClaimItem.cited_ids` are intersected with the sentence's parsed ids (claimcheck.py:1229) before
    storage, so they are bounded too.
  - `has_unusable_ids` short-circuits on `len > 12` before `int()`.
  - The claim check still marks a factual sentence that cites only an oversize id as unsupported or unchecked. Only the
    gate path in C1 regressed.
- **(b) Passages endpoint** (routes/tender.py:526-531).
  - The query still filters `EvidenceItem.tenant_id == me.tenant.id`, and the join pins `SourceDocument.tenant_id`.
  - Ignored ids return `{"passages": []}`, which says nothing about other tenants' numbering.
  - `max_length=400` bounds the `int()` input.
- **(c) NUL** (evidence.py:157). The replacement happens inside `search_evidence`, so all three callers are covered: the
  search route, the evidence-for-requirement route at routes/tender.py:420, and the draft worker at draft.py:468. Using a
  space rather than an empty string keeps words apart. That is fine.
- **(d) BH-4** (extract.py:34, 449).
  - The 4000 cap equals `RequirementIn/Patch.text` `max_length=4000`. Both count Python characters, and `FreeText` does
    not lengthen text.
  - `word_limit` is taken from the model item, not parsed from the cut text, so cutting off "(maximum N words)" loses
    nothing structural.
- **(e) Tests.** BH-1/2/3/4 hit the real routes. Boundary tests cover 2147483647 (saved, `outside_ids == [2147483647]`),
  2147483648, 20 digits, 0 and negatives. The gap is C1: no test asserts the gate or export behaviour for oversize ids.

## Suggestions (non-blocking)

1. **routes/tender.py:526-527.**
   - The `[:100]` slice is applied before negatives and oversize ids are filtered out. Sorted ascending, negatives use up
     slots first, so a mixed list can drop valid ids.
   - `- {0}` is redundant with the next line.
   - Filter first, then slice, and use `_cite.MAX_ID` instead of the literal `2147483647`.
2. **extract.py:449.** The cut is silent. Append a flag such as `text_truncated` so the checklist tells the reviewer that
   the stored question is shorter than the tender's. A question that long is unusual, and the reviewer should see the
   original.
3. **Unusable ids reuse the `citation_outside_set` flag** (routes/tender.py:458, draft.py:414), while `outside_ids` stays
   empty. The UI may show "outside the retrieved set" with no ids listed. A distinct flag, or listing the raw token,
   would be clearer.
4. **The worker path is untested.** `draft_answer` (draft.py:414) with a model answer containing `[E-2147483648]` has no
   test. Add one with ScriptedFakeAI or a stub.
5. **test_tender_bughunt_t249.py:29 and :46 duplicate setup.** The second test is a strict subset of the first; merge them.
6. **cite.py docstring line 29** ("The sentence then counts as uncited (fail closed)") is only true for sentences with
   fact triggers. Once C1 is fixed, say what actually blocks.

## Top issue

C1: cite.py:51 drops ids above int32 from `mentioned_ids`, the gate's fail-closed superset. A signed pack can now export
with a dangling `[E-2147483648]` (reproduced end to end, export 200). Remove the filter, since the gate never sends these
values to SQL, and add gate and export regression tests.
