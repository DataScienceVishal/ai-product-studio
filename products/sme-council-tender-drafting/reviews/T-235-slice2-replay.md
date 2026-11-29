# T-235 slice 2: offline replay of the claim-checker fixes

Offline, no model call, no spend. `eval/results/**`, `eval/ledger.jsonl` and `eval/budget.json` are untouched (git diff against main is empty for them). Replay = `eval/replay_checker.py` functions (`e4`, `e2`) with `RESULTS` pointed at `eval/results/L3` and at `eval/results` (the earlier recorded run), the new `claimcheck.apply_rules` against the recorded model claims and the full library passages. L3 rows keep `model_verdict` and `model_quote`, so the L3 replay is exact on the rule side. The top-level rows (earlier run) lost the model quote of rule-downgraded claims, so that replay keeps the two scenarios of T-230 (A kept, B rescued) and cannot show the rule 6 quote-scoping effect (sentinel quotes hold no figures). There is no separate L1 results file with claim rows; the top-level E2/E4 rows are the L1/L2 record.

## What changed in `claimcheck.py`

1. Polarity (`negated_by_evidence`): the span asserts a code or a multi-word accreditation name; a clause of the cited evidence (split on lines, bullets, `| |`, sentences, `;`, "but") that holds the same code or name together with a negation cue ("not held", "not certified to", "not been audited", "do not claim", "no ... certificate") makes the claim `unsupported`. A list line negates its items when the cue follows a colon; otherwise the cue must be next to the target with no comma and no positive word between. An honest negative span, "in the style of X" and "X-style" assert nothing. "Cyber Essentials" is not matched inside "Cyber Essentials Plus". Runs in `apply_rules` before the figure test, so a quote that already names the code no longer rescues it.
2. Scoped figures (`quote_scope`): a figure or code not in the quote must be in the table row (flattened table, split on `| |`) or the sentence that holds the quote; a quote that crosses a unit falls back to its whole passage. Rule 6: a number in an uncovered trigger must be in a supported claim's quote or its row/sentence AND keep a neighbouring word ("5 weeks" is not vouched for by "5 contracts"); codes and names stay passage-wide.
3. `NAME_FORMING` words (british, uk, english, security, cleaning, services, facilities, grounds, maintenance): a capitalised run made only of them must be in the evidence. Runs with a role or heading word still pass ("Grounds Maintenance Supervisor"); a single word is unchanged.
4. `sentence_spans` applies the `etc.` + Act/Regulations/Order join of `split_sentences`; tests document a glued cite after "No." and "e.g." (they split).

## Probes flipped (all 8 strict xfails removed, now plain passing tests)

Negation S02, S11, S19, S26, S36; route (a) S25 figure elsewhere in passage; route (c) wrong figure no claim covers (3c); all-generic client name "British Security Services".

## Numbers

| Measure | Before (main b5d24cd rules) | After |
|---|---|---|
| A6a seeded caught, L3 E4 replay | 40/40 | 40/40 |
| False-flag rate, L3 E4 replay | 8/130 = 0.0615 | 10/130 = 0.0769 (bar 0.15) |
| Flags, L3 E2 drafts (505 claims, 45 drafts) | 44 | 45 |
| Drafts with zero flags, L3 E2 | 22 | 22 |
| Flags, earlier E2 record, scenario A / B | 299 / 190 | 302 / 196 |
| A6a, earlier E4 record, A / B | 40/40 / 40/40 | 40/40 / 40/40 |
| False-flag, earlier E4 record, A / B | 0.377 / 0.231 | 0.377 / 0.231 |

(The recorded L3 E2 figure is 43; the 44 "before" is the slice 1 replay, which already differs by one sentence split in S09 1.2.)

New flags on L3 and why:

- E4 F15 (2 flags, one span, two claims): "week -5 ... week -4" joined from two table rows; each claim's quote holds one row, so the second week is no longer vouched for by the whole passage. The evidence does support it. This is the known residual "a claim joining several facts with a one-fact quote"; it is the whole of the false-flag rise.
- E2 S01 4.2: "92% ... eco-labelled ... in 2025/26": 92% is in the quote, the year only in another bullet of the passage. Year not supported by the quote's bullet: a real tightening.
- E2 S05 Q14 produced a false negation ("Cyber Essentials" vs "We do not hold ... Cyber Essentials Plus"); fixed in the second commit with a regression test.

Not covered by these fixes (still possible escapes): a negation phrased outside the cue list; "X and Y are both not certified" with a comma between; a positive claim whose negation is in a passage the claim does not cite; names built from a role word plus one name-forming word.
