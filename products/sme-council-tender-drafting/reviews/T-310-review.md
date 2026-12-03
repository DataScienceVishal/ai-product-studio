# T-310 review: opinion cap counts every occurrence (salvaged T-308 C4, M1/L1 re-check)

Branch `p/sme-council-tender-drafting/T-310` @ 71fc8c10, against `origin/main` @ a7b7a21d. Reviewer: `reviewer` (opus).

**Verdict: PASS**

## Summary

Diff is 3 lines in `app/backend/app/tender/claimcheck.py` (`apply_rules`), plus a new test file and a build note.
- The first cap pass now records `opinion_occ = {index in out: occurrences in uncited sentences}` (line 3108).
- The second pass (uncovered or unlisted opinion sentences, line 3194) sums those counts:
  `n_now = sum(opinion_occ.get(i, 1) for i, c in enumerate(out) if c.verdict == "opinion")`.
  Before the fix it counted each listed claim once.

I reproduced C4 on main and confirmed the fix closes it. The change can only turn an export into a block. I found no honest export
that is lost beyond the drafts that really go over the cap. The builder's M1/L1 claim holds: none of 27 lookalike, NBSP or
zero-width variants gets past main's opinion routes. If a variant exports, its ASCII twin (same words) exports too.

## Evidence

### 1. Count correctness (probe against branch and main, 12-sentence drafts so limit = 3 unless noted)

| Case | Opinion sentences | main | branch | Expected |
|---|---|---|---|---|
| listed x2 + 1 unlisted | 3 | export | export | export |
| listed x2 + 2 unlisted | 4 | **export** | block | block |
| listed x3 + 1 unlisted | 4 | **export** | block | block |
| listed x3 alone (second pass not run) | 3 | export | export | export |
| listed x4 alone | 4 | block | block | block |
| 2 distinct listed + 1 unlisted | 3 | export | export | export |
| fact-free (T-293c route) listed x2 + 1 unlisted | 3 | export | export | export |
| fact-free listed x2 + 2 unlisted | 4 | **export** | block | block |
| one claim spanning 2 opinion sentences + 1 unlisted (8 sents, limit 2) | 3 | block | block | block |
| fact-free claim spanning 2 sentences | 2 | block | block | block |
| same span listed twice by the model, x1 + 2 unlisted | 3 | block | block | export (see S1) |

- **No off-by-one.** The boundary case at exactly the limit (3 of 12) still exports. One more opinion sentence blocks it.
- **No double count with the first pass.**
  - `opinion_occ[i]` holds the same per-claim count that the first pass sums into `n_exempt`.
  - `n_now` counts only claims whose verdict is still `opinion`, so it is 0 whenever the first pass refused them (`n_exempt > limit`).
  - Rule-6 rows are appended to `out` as `unchecked`, so they are never in `n_now`. Their indexes come after every `opinion_cands`
    index, so the index keys stay valid.
- **The count can never be 0.** A candidate needs `not in_sentence`. The judged occurrence is the first one that has a marker of
  its own, so an empty `in_sentence` means that no occurrence has a marker. The count is therefore `len(occ) >= 1`, and the `.get(i, 1)`
  default is never reached for a candidate.
- **Claims spanning several sentences** cannot become opinions on either route:
  - route (a) needs `_words_of(span) == _words_of(sentence)`;
  - the `_fact_free`/`_ff_shape` regexes are anchored to one sentence.
  Such a claim stays `unsupported`, so the draft blocks. The pre-existing "one claim, one occurrence" under-count therefore cannot
  open a hole here.

### 2. Tests fail with the fix reverted

I made a scratch copy with line 3194 put back to `sum(1 for c in out if c.verdict == "opinion")`:
`1 failed, 12 passed`. The failing test is `test_mixed_listed_repeats_and_unlisted_opinions_count_every_occurrence`, which matches the
build note. The other three cap tests also pass on main. They lock in behaviour but do not test the fix (see S2).

### 3. M1/L1: lookalike, NBSP and zero-width variants against main (a7b7a21d)

For each variant I ran three routes: unlisted (rule 6), listed `kind=opinion` with verdict unsupported (T-293a/c), and listed with
verdict supported. All three run behind a supported cited claim, so the cap and the has-cited guard do not decide the result.

- **Blocked on every route (24):**
  - Cyrillic `а` in "all", Cyrillic `о` in "only", Cyrillic `е` in "free", Greek `ο` in "provide";
  - fullwidth "always";
  - ZWSP inside "always", ZWJ inside "never", ZWNJ, word joiner U+2060, soft hyphen, BOM, combining acute, RTL override U+202E;
  - Kelvin sign as the first word, Kelvin in "keep";
  - long s in "service", the `ﬁ` ligature, circled digit, superscript 2;
  - NBSP hiding "free of charge", NBSP in "same day";
  - Cyrillic in a fact-free shape, ZWSP in a fact-free shape;
  - controls: ASCII "all", "always", "provide".
- **Export (4):** NBSP, U+202F and U+3000 in "We care about quality.", and NBSP in "We would be glad to discuss the schedule with you."
  These export because Python's `\s` treats those characters as whitespace. The words are identical to the ASCII control sentences,
  which export the same way, so this is not a bypass.
- **Why it holds:**
  - `_opinion_words_ok` and `_fact_free` refuse any token that is not alphabetic, apart from `.`, `!` and `,` in the self-description shape.
    Format characters and combining marks become their own `\S` token, so they are refused.
  - A token whose casefold differs from itself is refused, except a title-cased first word.
  - A lookalike letter makes a word that is not in the closed vocabulary or the shape regexes.
  - The only casefold-to-ASCII mappings (Kelvin sign, long s) land on the same visible word, so the meaning does not change.

### 4. Test suite

`cd app/backend && /usr/bin/python3 -m pytest -q -n 4 -o addopts="" tests/ -k tender` on the branch: **7820 passed, 46 xfailed in 424.90s, exit 0.** `tests/test_tender_claimcheck_t310.py` alone: 13 passed (and 1 failed / 12 passed with the fix reverted, above).

## Critical issues

None.

## Suggestions (non-blocking)

- **S1, pre-existing over-count, fail-closed** (`claimcheck.py` ~3108 and 3194). `opinion_occ` is keyed by claim index, but the
  first pass deduplicates by span (`by_span`, T-293). If the model lists the same opinion span twice, `n_now` counts it 2k times
  where the first pass counts it k times. Main has the same mismatch (counting 1 per duplicate), so my "DUP" probe blocks on both
  main and the branch. The fix makes it slightly broader, and it is safe (it blocks), but an honest draft near the cap can be blocked.
  Fix: sum over distinct spans, e.g. `n_now = sum(n for s, n in by_span.items() if any(c.span == s and c.verdict == "opinion" for c in out))`,
  with `by_span` hoisted out of the `if opinion_cands` block.
- **S2, weak tests.**
  - `test_repeated_listed_opinion_counts_every_occurrence`, `test_repeated_opinion_mixed_with_other_opinions_blocks` and
    `test_repeated_unlisted_opinion_blocks` all pass with the fix reverted. The first is decided by the first pass, the other two
    by the plain `n_now + len(unc_ops)`.
  - Rename them or add a docstring saying they are locks on behaviour, or change one into a second boundary test that fails on main
    (e.g. listed x2 + 2 unlisted in 12 sentences).
  - Add the export-at-boundary case (listed x2 + 1 unlisted in 12 sentences) so a future over-count fails a test.
- **S3, NBSP parametrize case is not testing NBSP.** `"We care about quality in all we do."` blocks because of "all"
  (OPINION_NEVER), whatever the space character. Use a sentence whose ASCII twin exports, and assert it is still not an M1 bypass:
  NBSP is whitespace, so the honest assertion is that it *exports* like its twin. Or drop the case.
- **S4, build note location.** `T-310-build.md` sits at the product root. Other build and review notes live in `reviews/`.
- L2 (the signer ticks each opinion sentence) is correctly left out: it overlaps T-292.
