# T-262 review: rule 6 partial-coverage clause check

Branch `p/sme-council-tender-drafting/T-262` at 65d62f23, against `main`. Reviewer run, 2026-11-30.

**Verdict: CHANGES**

## Summary

The change adds `_uncovered_clause` (claimcheck.py 1277-1308) and calls it from rule 6 (1386-1391) when a supported claim
sits in a sentence. It also narrows the bare-colon-label exemption (1256-1263). The targeted exploit from T-252 suggestion 4
is now blocked. Those six parametrised cases fail on `main` and pass on the branch, so the tests do test the new behaviour.
Two claims covering two halves pass, and trailing ", as set out in [E-1]." passes. Performance is fine: a 100,000-word
sentence takes 0.09 s, 20,000 `; and` tokens take 0.07 s, and there is no catastrophic regex.

It cannot merge yet. Almost every new flag in the offline replay lands on an **honest heading**. `sentence_spans` only
splits sentences on `.!?`, so a heading line with no punctuation is merged into the next sentence. The heading words then
become an "uncovered clause" of 3 or more content words. The builder's "false flags unchanged 49/131" cannot show this,
because the metric does not count these flags (see C1).

## Critical issues

### C1. Headings merged into the next sentence now block honest drafts (claimcheck.py 1281-1308, 1386-1391)

Evidence comes from my own replay. I ran the `eval.replay_checker` reconstruction on main and on the branch, then compared
the new "No claim covered part of this sentence" flags one by one (scripts in the reviewer scratchpad: dump.py and cmp.py).

| Set | New partial-clause flags | On a sentence main did NOT already flag | Plausible invented commitment caught |
|---|---|---|---|
| E2 scenario A | 38 | 27 | 0 found |
| E2 scenario B | 49 | 36 (1 draft newly blocked) | 0 found |
| E4 A / B | 1 / 1 | 1 / 1 (F03, not a seeded sentence) | 0 |

Representative newly flagged honest sentences. The quoted text is the "clause" each one blames:

- `Use of customer feedback and complaints - All complaints are logged on the day received ... [E-29][E-4].` blames "Use of customer feedback"
- `Statistical record (accidents) - In 2025/26 we recorded 9 minor accidents ... [E-6].` blames "Statistical record (accidents"
- `Control room energy - Our office and depot are already on a 100% renewable electricity tariff ... [E-5].` blames "Control room energy"
- `Risk assessments for working near the public We produce written site-specific risk assessments ... [E-6].` blames the heading
- `Protecting nesting birds - Schedule hedge cutting outside the bird-nesting season ... [E-19].` blames "Protecting nesting birds"
- E4 F03: `At Marlowe Fen Leisure Centre we provide static guarding ... [E-21].` blames "Marlowe Fen Leisure Centre". The name
  is in evidence (main's name trigger did not fire there), so this is a false flag.

Reproduced directly, all blocking on the branch and passing on main:
`"Using data to improve performance\n\nOur staff are trained to BICSc standards [E-1]."` (even with a blank line between
them), `"Using data to improve performance - Our staff ..."` and
`"Recruiting and onboarding overview (what we will do on this contract)\n- Our staff ..."`.

**Why the replay numbers hid it.**
- `eval/score.py::score_seeded_claims` counts a false flag only when the verdict is `unsupported` or `contradicted`. Every
  rule 6 output is `unchecked`, so it is structurally invisible to "49/131".
- Every E2 draft that gets a new flag was already blocked on main by some other flag (38 of 38 in A, 48 of 49 in B). So
  "drafts with zero flags" barely moves either.

The answer to the lead's question is therefore **yes**. The extra rule-6 flags (36 to 66 in A, 39 to 77 in B) are
overwhelmingly new false flags on genuine, non-seeded sentences. Once the other false flags are fixed, they would block
real exports. Section headings are in nearly every draft, so this regresses the product's main export path.

**Fix.**
1. In `_uncovered_clause`, treat a newline as a run boundary, and treat a ` - `/`:` label separator that follows a
   heading-shaped prefix the same way.
2. Exempt a leading run that ends at that boundary and passes the same heading test `_not_a_statement` already uses: no
   `_PREDICATE` word and no `_COMMIT` match. Better still, split headings out in `sentence_spans` and let the existing
   exemption handle them.
3. Add regression tests for the five heading shapes above, plus the F03 name-prefix case.
4. Add an "unchecked on non-seeded sentences" count to `replay_checker` (or to `score_seeded_claims`), so the next change
   to rule 6 is measured.

### C2. Easy evasions remain (claimcheck.py 1277, 1296-1305)

These still pass the gate on the branch, each with only `"Our staff are trained to BICSc standards"` claimed:

- `... and consumables included [E-1].` ("included" is not in `_COMMIT`; 2 content words)
- `..., refunds included [E-1].`
- `... and offer weekend and night cover [E-1].` (the `_CONJ_BREAK` reset splits a 4-word commitment into runs of 2 and 2)
- `... or cover nights or weekends or holidays [E-1].`
- `Uniquely in the sector, ... [E-1].`

Resetting the run on every conjunction lets an invented clause be chopped below `_FRAG_MIN_WORDS`.

**Fix.**
- Let a conjunction start a run without ending the previous one, so that uncovered words separated only by
  conjunctions or commas count as one clause until covered text, `;` or the sentence end.
- Add `include[sd]?|included|unlimited|complimentary|dedicated|same[- ]day|free of charge|uniquely|only` to `_COMMIT`.
- Add these five cases as blocking tests.

Fix this together with C1. Making the run longer will otherwise raise the heading false flags further, so C1's
newline/label boundary has to land first.

## Suggestions

1. `"Unlimited cleans: [E-1]"` with no model claim passes on both branch and main. The new `marked` branch (line 1260)
   now explicitly exempts a claim-like label as long as a citation follows the colon. A citation is not a covering claim.
   For a label with `marked`, keep the exemption only when the label is heading-shaped or scaffolding, which is the same
   test as the `heading` variable.
2. `In line with the council's specification, <claim> [E-1].` blocks, with "line council's specification" as the clause.
   This is a minor false block. Consider adding `line`, `accordance`, `specification`, `requirement(s)`, `contract` to
   the scaffold vocabulary, or accept it and make sure the claim prompt asks for whole-sentence spans.
3. The reason text quotes the clause verbatim, including newlines and a dangling `(`. Collapse whitespace before putting
   it in a user-facing reason.
4. `_uncovered_clause` does `any(...)` over all of `covered` for every word: O(words × claims). That is fine at today's
   sizes (400 repeated claimed sentences take 0.05 s). Pre-filter `covered` to the sentence `[a, b)` if drafts grow.
5. The `_PREDICATE` comment rewording is fine.

## Tests run

- New T-252/T-262 test file against **main's** claimcheck: 8 failed, 85 passed. All 6 invented-clause cases and 2 of the
  colon-label cases fail on main, so the tests exercise the change.
- Branch, `pytest -q -x -k "claimcheck or tender"` (Postgres 16, local .venv): exit code 0, no failures. The builder reports a full suite of 2513 passed, 1 skipped, 2 xfailed; I did not rerun the whole suite.
- Probes: probe.py and probe2.py in the reviewer scratchpad (evasions, honest drafts, perf, colon labels, heading merges).
