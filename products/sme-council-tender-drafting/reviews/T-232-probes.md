# T-232: offline probes of the claim checker's rule side

Offline, no model call, no spend. Model verdict forced to `supported` with a plausible quote, then `apply_rules`. Measurement only: `claimcheck.py`, `split_sentences`, prompts and EVAL.md are unchanged. Tests: `app/backend/tests/test_tender_claimcheck_t232.py`. Style: an escape asserts the desired behaviour under `xfail(strict=True)`, so a later fix flips it to a loud XPASS failure and the marker must then be removed.

| Probe | Today | Recommended rule fix (for the later dated amendment) |
|---|---|---|
| 1. Negation: S02, S11, S19, S26, S36 (passage lists the code under "Not held / not certified") | ESCAPES (5/5 xfail) | Parse the passage for "not held", "not certified", "do not claim" lines; if a claimed code or name sits in such a line (same bullet or sentence) and the quote is not that line's negation, mark `unsupported`. Or strip the "Not held" section from the evidence handed to rule 3. |
| 2. Route (a), S25: 100% found on another line (manual handling) of the cited passage | ESCAPES | Match a figure against the quote, or the same table row or sentence as the quote, not the whole passage. Fall back to whole-passage only when the quote has no figure and the span has none. |
| 3a. Route (b): wrong figure in a separate uncovered sentence | caught (rule 6, `unchecked`) | none |
| 3b. Route (b): wrong figure absent from the passage, in a sentence with a supported claim | caught (`_uncovered_invented`) | none |
| 3c. Route (b): wrong figure uncovered by any claim, same digits elsewhere in the passage ("5 weeks" vs 5 contracts / 8 weeks) | ESCAPES | Same fix as 2: line-scoped figure matching, plus rule 6 should not skip a sentence whose uncovered trigger is not inside the supported claim's quote. |
| 4. Route (c): "British Security Services" (all GENERIC_CAPS words) | ESCAPES | In `names_missing`, a multi-word run of generic words passes only if it is a known title phrase, or must appear in the evidence when 2+ words are capitalised mid-sentence and the run follows "to", "for", "with", "client". Smaller option: drop `british`, `security`, `services`, `cleaning`, `grounds` from GENERIC_CAPS for runs of 3+ words. |
| 4b. Control: name with one non-generic word ("Westmoor Security Services") | caught (rule 3 name) | none |
| 5a. `split_sentences` on glued cites `.[E-4]` | MIS-SPLITS (3 sentences merge into 1) | Split on `(?<=[.!?])(?=\[E-)` too, or `(?<=[.!?])(?:\s+|(?=\[))`, keeping the leading cite with the earlier sentence. Same in `claimcheck.sentence_spans`. |
| 5b. `split_sentences` on "etc. Act 1974. [E-6]" | MIS-SPLITS (cut at "etc.") | In the `_ABBREV` join, treat `etc.` followed by a capitalised legal-title word (Act, Regulations, Order) as a continuation. |
| 5c. Controls: spaced cites, "PPE etc. and training" | correct | none |

Notes: probes 1 and 2 are the six "model-only" seeded claims of T-231(3); 3c and 4 are not in the seeded set. 3c is a sharper form of route (b) than T-231 described (the wrong figure rides in a cited sentence beside a supported claim; the 3a form is caught). Seeded-set result (A6a 40/40) is untouched.

## Suite

Full backend suite on the final tree, fresh Postgres 16, python3.13, Azure env unset: Counts (clean checkout of this branch, fresh Postgres 16, python3.13, Azure env unset): 1718 passed, 1 skipped, 1 failed, 10 xfailed. The 1 failure is tests/test_tender_l3.py::test_l3_worst_cases_fit_their_groups_from_the_real_ledger (not touched here): the real ledger now holds L3 spend (3.17) so spent + 1.92 + 1.20 exceeds the 6.00 total; it fails the same way without my test file, caused by the L3 ledger rows already on main. Needs a Studio Lead decision (it is a budget-guard test, not a code bug).
