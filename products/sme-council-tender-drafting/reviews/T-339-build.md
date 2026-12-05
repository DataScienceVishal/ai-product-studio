# T-339 (a): added-content rule (ADDED_CONTENT_RULE)

Offline only; no model call, no spend; ledger, budget files and eval/results/** untouched. Measure: `python3 eval/t339_measure.py -v`.

## Rule
`added_content_missing(span, scope, evidence)` in `app/backend/app/tender/claimcheck.py`, wired in `apply_rules` after the T-326 purpose-phrase rule. A model-`supported` claim becomes `unsupported` (decided_by rule, signer attests, never hard-block) when:
- (a) a word coordinated with and/or (`X and Y`, `X, Y and Z`) is not backed by the quote's own row or sentence, when the conjuncts are all participles or all noun-like (mixed or verb-like pairs are a clause join and skipped), and either another conjunct is backed or the pair is exactly two unbacked nouns; backing = stem, hyphen part, shared 5-letter root, small synonym groups;
- (b) a bare noun whose `sub`/`non` form is what the scope says ("contractors" vs "any subcontractor"), ignoring heading labels ("**Contractors:**");
- (c) an absolute (entire, at all times, without exception, in every case) the quote lacks.
Names, capitalised words, acronyms, figures and generic tender words are skipped. One pass, at most 4000 tokens; timing test on crafted 30 KB inputs (< 0.1 s each).

## Numbers
- Honest cost on recorded L3+L4 model-supported claims: 19 of 1,288 newly flag (1.5%), this rule alone (upper bound). qa-honest: 4 of 168 (2.4%; earlier rules gave 0/168): L3/L4 "Contractors must show insurance..." (qa honest, but it is T-325 row 26), "Routes and patrols...", "security and key-holding...". qa-unsupported: 4 of 7 (in-sample rows 5, 48, 49, 97). Not in qa sample: 11. Several of those 13 are honest-looking verb pairs ("allows and begins", "logged and acknowledged") that the noun/participle filter cannot separate without a POS tagger.
- In-sample rows (diagnosis only): caught 5, 26, 48, 49, 97 (5 of 6). Row 96 ("accidents and incidents") is not caught: the quote's label "Incidents:" backs the word, so catching it would also flag honest claims that reuse a heading.
- Existing attack grids and full suite: see below.
- Full backend suite on the final tree (pytest, Postgres 16 local): 0 F, 0 E; progress characters 9,511 passed, 2 skipped, 48 xfailed (counted from the progress dots because this pytest config prints no summary line). Includes all existing attack-grid tests (0 new exports) and the 10 new T-339 tests. One mid-run failure (t293d `vehicles and employs 30 staff`, a verb pair) was fixed by skipping right conjuncts that take an object.
