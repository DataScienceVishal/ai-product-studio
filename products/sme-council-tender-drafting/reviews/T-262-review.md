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

## Re-review (e4d60a9f)

Reviewer run, 2026-11-30. Branch head e4d60a9f against `main` ea5d4dab.

**Verdict: CHANGES** (one narrow fix. C1 is fixed. C2 is fixed for the five listed cases, but the same bug class remains for the
commitment words that are also stop words.)

### C1 (honest headings): fixed

- I ran my own offline replay (`eval.replay_checker`, no model calls) on the main tree (with only the branch's eval/score.py and
  replay_checker.py applied, so the metric is the same) and on the branch tree:

  | Set | main | branch |
  |---|---|---|
  | E4 A: seeded caught / unchecked on non-seeded / false flags | 40/40, 0, 49/130 | 40/40, 0, 49/130 |
  | E4 B | 40/40, 0, 31/130 | 40/40, 0, 31/130 |
  | E2 A: rule-6 unchecked / partial-clause flags / zero-flag drafts | 36 / 0 / 0 | 37 / 1 / 0 |
  | E2 B | 39 / 0 / 1 | 40 / 2 / 1 |

  The partial-clause flags were 38 (A) and 49 (B) at 65d62f23. They are now 1 and 2. This matches the builder's numbers.
- **The residuals are real partial coverage, not false flags.** All of them come from E2 row 32.
  - A and B: `Team composition and staffing approach\n- Proposed team model: a mix of licensed front-line officers, supervisors,
    cleaning operatives and relief staff drawn from our existing models: we deploy licensed officers ... (we hold 16 front-line
    licences company-wide) ... [E-18].` The only supported claim covers "we deploy licensed officers ... 16 front-line
    licences". The team-mix assertion is a separate factual statement with no claim, so flagging it is the intended
    fail-closed behaviour. The heading "Team composition and staffing approach" and the label "Proposed team model" were
    correctly dropped. This is the +1 in both scenarios.
  - B only: the relief-bank sentence ("9 relief cleaners and 4 relief security officers available at 4 hours' notice ...
    [E-13]"). Main **already** flags this sentence in B as rule-6 unchecked ("No claim covered the facts in this sentence"). The
    branch only changes the reason text, so nothing new is blocked. The uncovered part holds three figures.
- The eight honest heading shapes from the first review now pass and are regression tests. So do the F03 name prefix and my
  extra controls: "Quality assurance\n...", "Using data to improve performance\n\n...", and "Recruiting and onboarding overview
  (what we will do on this contract)\n- ...".

### C2 (evasions): the five listed cases are fixed, but the same class remains

All five C2 cases now block: "consumables included", "refunds included", "offer weekend and night cover", "or cover nights or
weekends or holidays" and "Uniquely in the sector". So do "free of charge", ", always", "and never late", ", same day", ", all
included" and "plus a price freeze for the whole term".

#### R1 (critical). Commitment words that are also stop words never fire (claimcheck.py `_uncovered_clause`, lines 1351 and 1357-1360)

`_uncovered_clause` drops every `_STOP` word before it builds a run (line 1351: `w.casefold() in _STOP ... continue`). It then
runs `_COMMIT_CLAUSE` on `txt`, which is the run's content words joined with spaces (line 1357). `within`, `every`, `will`,
`no`, `at` and `all` are all in `_STOP` (via `_COMMON_FIRST`), so five of `_COMMIT`'s own alternatives can never match: `within`,
`every`, `will`, `no extra` and `at no`. The docstring says a run "is an uncovered clause when it holds a commitment word". For
these words that is false. A short clause of 2 or fewer content words then passes:

Each draft below has only `"Our staff are trained to BICSc standards"` claimed and supported with E-1, and each passes on the branch
and on main:

- `Our staff are trained to BICSc standards at no extra cost [E-1].` (run = "extra cost")
- `... at no cost [E-1].` / `... at no charge [E-1].`
- `..., within one hour [E-1].` / `... within the hour [E-1].`
- `... every day [E-1].`
- `... and we will refund [E-1].`
- `... with no call-out fee [E-1].`
- `... - no extra cost [E-1].`
- `Weekend cover - no extra cost - Our staff ... [E-1].` and `Weekend cover: at no cost\nOur staff ... [E-1].`

These are the M3 wording ("within one hour ... at no extra cost") that T-252 and T-262 exist to block. They are price and
response-time commitments, the most damaging kind in a tender. Main passes them too, so this is not a regression. But the change
claims to close this class, and the C2 fix was requested for exactly this shape.

**Fix (small, in one function).**
1. Keep stop-word tokens in the run as span positions. Use them for the run's raw text, but do not count them towards
   `_FRAG_MIN_WORDS`.
2. Match `_COMMIT_CLAUSE` against the raw draft slice of the run, `draft[first_token_start:last_token_end]` (marks already
   blanked), not against the joined content words. Apply the same raw-slice match in the `n == 0` name-phrase test.
3. Add blocking tests for at least: `at no extra cost`, `at no charge`, `, within one hour`, `every day`, `and we will refund`,
   `- no extra cost`, and `Weekend cover - no extra cost - <claimed sentence>`.
4. Re-run the replay and record E2 partial-clause flags. A rise beyond a handful must be inspected the same way as the residuals
   above.

### Heading heuristic: adversarial probe (residual risk, not blocking)

I tried to smuggle invented commitments in as a heading before " - ", ":" or a newline, and as a leading capitalised name phrase.

- **Caught:** `One-hour emergency callouts at cost price - ...`, `Mobilisation fee waived - ...`, `Living wage for all operatives - ...`,
  `Zero accidents last year - ...`, `Replacement of any operative on request: ...`, `Service credits paid for missed cleans: ...`,
  `Carbon neutral since 2019 - ...`, `Weekend cover at no extra cost - ...`, and an invented clause after a mid-line " - " or after
  `and\n`. Every leading title-case phrase blocks: `Price Freeze For The Contract Term our staff ...`, `Two-Hour Emergency Callouts And
  Weekend Cover, ...` and `Living Wage Foundation Accredited, ...` fall to the main rules. A heading never hides a later clause,
  because the last segment of a sentence is never dropped.
- **Still pass (heading-shaped, verbless commitments):** `Price freeze for the contract term - <claimed>`, `Weekend and bank holiday
  cover at standard rates - ...`, `Two-hour emergency response - ...`, `Carbon neutral operations - ...`, `Twelve years serving
  councils - ...`, `Response time: one hour: ...`, `Service credits for missed cleans: ...`, `Penalty-free cancellation: ...`, and the
  bullet form `- Weekend cover at standard rates\n- <claimed sentence>`. All of these also pass on main.
- An inconsistency to note: the same line as its **own** sentence (`<claimed>.\nPrice freeze for the contract term`) blocks on
  main and on the branch, because `_not_a_statement` is narrow (6 words or fewer, title case, a gap bullet next). As a prefix
  merged into a claimed sentence, it passes, because `_heading_prefix` is looser (12 words, any case, no shape test). No word list can
  tell "Price freeze for the contract term" apart from "Use of customer feedback and complaints". The replay shows the looser test is
  needed for honest sentence-case headings, so I accept it for this task. **Follow-up (suggestion S1):** split lines in
  `sentence_spans`, or run rule 6 per line, so that a verbless line gets the same treatment wherever it sits. The commitment-word gate
  then runs on each line once R1 is fixed.

### Other notes

- S2. `unchecked_non_seeded` is only asserted as 0 (test_tender_eval.py line 421). Add one case where a non-seeded `unchecked`
  claim counts as 1, so the metric cannot silently stay at zero.
- First-review suggestions 1, 2 and 4 are still open (the builder says so). None blocks.
- `_heading_prefix` refuses a segment containing covered words, so a heading drop can never hide claimed text. Performance is
  unchanged in kind: two linear passes over tokens.

### Tests run (exact tree e4d60a9f, Python 3.11 venv at /tmp/claude-0/v, Postgres 16 local, per-run DB)

- `tests/test_tender_claimcheck_t252.py tests/test_tender_eval.py`: 359 passed.
- Full backend suite: 2529 passed, 1 skipped, 2 xfailed, 0 failed (561 s). This matches the builder's report.
- Replay: `PYTHONPATH=$PWD:$PWD/app/backend python -m eval.replay_checker` on both trees (numbers above).
- Probes: probe.py and probe2.py in the reviewer scratchpad. They hold 46 heading and evasion probes plus 23 stop-word and line probes,
  each run on main and on the branch.
