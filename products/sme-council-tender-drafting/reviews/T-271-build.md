# T-271 build: T-268 review findings 1-4, 6 and T-262 S1

Branch `p/sme-council-tender-drafting/T-271` off origin/main. Files: `app/backend/app/tender/claimcheck.py`,
`app/backend/tests/test_tender_claimcheck_t271.py` (new). Offline only, no model calls, nothing tuned to T-242/T-242b/T-245/T-247.

## What changed

1. **Finding 1 + S1: variant chosen, and why.** Splitting lines into their own sentences (or running rule 6 per line) cannot work
   on its own: a heading line that is its own sentence has no claim, `_not_a_statement` only exempts it when a `[NEEDS FIRM INPUT`
   bullet follows, so every honest heading would become "No claim covered this sentence". `_uncovered_clause` already walks the
   text line by line (segments ended by a newline, " - " or ":"), so the per-line step exists. What was wrong is the single word
   list. Safest variant: two tiers in `_verbless_hit`.
   - STRONG words block on their own (freeze/frozen, penalty, cancellation, refund, call-out, SLA, 24/7, surcharge, priority, zero,
     "next (working) day", "fixed pricing", "price lock/cap/match", "<number> <time unit>").
   - WEAK heading nouns (emergency, weekend, bank holiday, rates, credits, discounts, rebates, neutral) block only with a qualifier
     (for, at, throughout, within) or a commitment companion (cover, response, attendance, pricing, price, charges, fees, uplift,
     premium), or with one weak word from each class ("Weekend rates").
   Result: "Emergency procedures - ", "Weekend working arrangements: ", "Staff turnover rates - ", "Bank holiday arrangements - ",
   "Carbon neutral operations - ", "Credit checks and references - ", "Discounts and rebates policy - ", "Section A: Emergency planning\n"
   no longer block. All T-268 verbless cases still block.
2. **Finding 2.** Bracket text now goes through the strong tier with short time units only (hour/minute/day), so
   "Pricing (frozen for three years) - " and "Response (two hours): " block while "(10 weeks to go-live)" passes. The last segment
   after a boundary is checked too ("<claimed> [E-1] - price freeze.", ": weekend rates.", " - one-hour response."). Vocabulary added as above.
3. **Finding 3.** The "Within <Name>" exemption no longer applies when the word is a commitment word (`_COMMIT_CLAUSE.fullmatch`) or
   one of all/each/any/no/per/next/same/hours/minutes/days/weeks/months/years or a number (first part before a hyphen, so
   "Forty-Eight" counts). "Within Eastvale" still passes.
4. **Finding 4.** `\bwaiv(?:e[sd]?|ing|ers?)\b`; added "around the clock", "all year round", "on all <up to 2 words> sites".
5. **Finding 6.** New test asserts the reason names the clause for the Staffing case (`Staffing - Price freeze ...` gives "part of this
   sentence" with "Price freeze"). The old `Staffing\n` case in the T-268 test was left as is.

## Tests

- New file: 46 tests, all pass on the branch. Against main's `claimcheck.py` (scratch copy): 33 failed, 13 passed (32 behavioural
  failures plus the linearity test, which references new regex names). The 13 that pass on main are the honest-heading and
  within-place-name cases that were either already fine or are passed-on-both by design plus control cases.
- t252 + t271 together: 198 passed.
- Full backend suite on the final tree (code identical to the pushed head): 2630 passed, 1 skipped, 2 xfailed, 0 failed (323 s).
- No new skip or xfail.

## Offline replay (`python -m eval.replay_checker`)

E4 seeded caught 40/40 in old, A and B; unchecked non-seeded 0 (A and B). E2 rule-6 unchecked: A 37, B 40 (baseline A 37/B 40).
Partial-clause flags: A 1, B 2 (baseline A 1/B 2). No movement.

## Timings (linear regexes, no nested quantifiers)

100k-char adversarial inputs through `apply_rules` (seconds): 4000x "Emergency procedures - Weekend rates ( " 0.05; "no a " x25000 0.15;
"one" + 100k spaces 0.007; 100k digits 0.08; "one-" x25000 0.06; "Within A A ..." 0.06; 50k "- (" 0.10. Each new regex alone on 100k
chars: well under 10 ms.

## Residual risks

- **Pre-existing quadratic in `names_in`/`names_missing`** (not the regexes): a ~300k-char single sentence made of 30000 capitalised
  one-word lines ("Emergency\n" x30000) took ~90 s on this branch. Main takes 0.02 s on that input only because it returns early on
  the first blocked heading; main shows the same slowness with "Staffing\n" x4000 (1.7 s). Drafts are model output of a few thousand
  characters, so this is not reachable in practice, but a cap on sentence length in `fact_triggers` or a faster `names_in` would remove it.
- The weak tier is still a word list: "Weekend cover - ", "Emergency response - " block (companion words), but a weak word with an
  unlisted commitment companion (e.g. "Emergency callout-free") would pass the verbless check; fact triggers and `_heading_prefix`
  still apply to the rest.
- Honest headings that hold a digit or a number word ("Section 4: Emergency planning", "Section Four:") still block through the
  existing fact trigger or `_PREDICATE`, independent of this change; the task example with "4" therefore needs "Section A:" to pass.
- "priority" and "zero" are strong, so honest headings "Priority areas", "Zero harm policy" now fail closed.

## Round 2 (reviewer CHANGES, a3ffa0eb)

- Weak tier now fails closed: after removing the weak words, every other word of the segment must be in a small honest-heading list
  (procedures, arrangements, policy, planning, turnover, checks, references, operations, working, staff, carbon, and/of/the...). So
  "Rates fixed", "Rates unchanged", "Discounts available", "Discounts on renewal", "Rebates on volume", "Emergency team on standby",
  "Weekend availability" block (tests cover each, plus "Prices held", "Fees capped", "Charges frozen", with " - ", ": " and newline).
  The `_VL_QUALIFIER` list is gone (subsumed).
- Reversed price terms ("rates/prices/fees/charges/costs fixed|frozen|held|locked|capped|unchanged|guaranteed|protected|stable|static") are strong.
- A later uncovered run (after ";" or ",") that holds a strong verbless term blocks: "<claimed> [E-1]; price freeze." and
  ", with a price freeze." (strong tier only, so honest tails stay passing).
- Finding-1 honest headings still pass (all 7 listed, tests unchanged). Bracket-inside weak tier (review suggestion 2) and `names_in` (3) left open.
- Replay unchanged: E4 caught 40/40 old, A and B; unchecked non-seeded 0; E2 rule-6 unchecked A 37, B 40; partial-clause A 1, B 2.
- t252 + t271: 236 passed. Full suite on the final code tree: 2668 passed, 1 skipped, 2 xfailed, 0 failed (333 s).

## Round 3 (reviewer CHANGES, 4dd3bd2e)

- `_uncovered_clause` now also judges each heading line that holds a ':' or dash separator as one unit (uncovered words of the whole line
  joined, through `_verbless_hit`), so "Rates: fixed for the term", "Rates: unchanged for the term", "Rates: held", "Rates - fixed",
  "Discounts: available", "Weekend - availability", "Pricing: frozen" block with ':', ' - ', en dash, em dash, and a newline or space before the claim.
  Honest split headings ("Weekend working arrangements: ", "Section A: Emergency planning", "Discounts and rebates policy: ") still pass.
- Tests: t252 + t271 297 passed. Full suite on the final code tree: 2729 passed, 1 skipped, 2 xfailed, 0 failed (348 s).
- Replay unchanged: E4 caught 40/40 (old, A, B), unchecked non-seeded 0; E2 rule-6 unchecked A 37, B 40; partial-clause A 1, B 2.
