# Review: T-376 slice 2 item f (opinion shape refuse), branch p/sme-council-tender-drafting/T-376-s2 @ 0c6d383a

**Verdict: CHANGES**

## Summary
`_opinion_shape_ok` / `_OPINION_SHAPE_REFUSE` (claimcheck.py:4521-4545) and `_OPINION_RULE_REFUSE` close the item-f leak: probe_t301b f goes 30/30 -> 0/30
invented exporting; a, b, c, d, e unchanged (0/4, 18/38, 3/4, 3/3, 0/14; honest blocked 0). Targeted tests t376_f + t291 + t293b: all pass (~506, 0 failed).
Fail-closed direction is right and the rule-path cost is small. But the model-path bar (honest newly blocked = 0) is not met.

## Evidence: 23 new honest + 18 new invented probes (scratch script, rule path = [CL] only; model path = + kind="opinion" item)
Honest, newly blocked (main -> branch):
| sentence | rule | model |
|---|---|---|
| We do the work well. | p -> B | **p -> B** |
| We do the job right. | p -> B | **p -> B** |
| We want them to feel valued. | p -> B | p -> p |
| We care about our team and want them to feel valued. | p -> B | p -> p |
| We want the money to do some good. | p -> B | p -> p |
The other 18 honest probes are unchanged (14 pass both paths, 4 already blocked on main because of out-of-vocab words, e.g. "real", "things", "heart").
Common SME phrasing still passes: "Our team cares about quality.", "We feel our team does good work.", "We do our work with care.",
"We care about doing the job well.", "We take pride in doing the job properly.".

Invented: 14 of the 15 new variants that leaked on main now block on both paths ("We are your team.", "Our team is your team.", "We make money for them.",
"We do work to the high standards.", "We are the team for the job.", "The money is good.", ...). One escapes on the model path:
"We make the money." (rule B, model **p**): `\bmake (?:good )?money\b` does not cover "make the money"; on the rule path it is caught only by the bare `money` in `_OPINION_RULE_REFUSE`.

## Critical
1. **claimcheck.py:4525, `\bdo(?:es)? the (?:work|job) (?:right|well)\b` in `_OPINION_SHAPE_REFUSE`, applied on the model path at ~4846.** Blocks the
   standalone honest opinions "We do the work well." / "We do the job right." on the model-labelled opinion path (2 honest model-path blocks; bar is 0).
   The branch's own NEXT-T-376-s2.md lists "We do the work well" as an honest T-293b opinion row. Fix (pick one, log in DECISIONS.md):
   (a) keep the clause only on the rule path (move it to `_OPINION_RULE_REFUSE`) and close the two harness rows that need it
   ("We do the work well and our team do it properly.", "We do the work right, it is how we do it.") with a narrower model-path shape, e.g. refuse a
   second clause after "right/well" (`(?:right|well)\b\s*(?:,|and\b)`); or (b) record an explicit decision that "do the work/job right/well" is a
   performance claim, not an opinion, and add both standalone sentences as invented cases in test_tender_claimcheck_t376_f.py. Then rerun the probe.

## Suggestions
- Widen money shape to `\bmake (?:the |good |some )?money\b` so "We make the money." blocks on the model path; add it to INVENTED in the test.
- `\bdo(?:es)?\b[^.!,]*\bfor\b` spans the whole clause; it will also block honest model-path "We do our best for the community." if those words ever enter the
  vocab. Acceptable (fail closed), but note it next to OPINION_VOCAB so a later vocab widening is measured.
- The test's HONEST list includes "We want the money to do some good." only on the model path; add a rule-path test asserting it now BLOCKS, so the
  documented honest cost is pinned rather than incidental.
- Rule-only honest cost (them/money sentences) is fail-closed and small (3 of 23 probes); accepted.
