# T-341 pre-registration (committed before any live call)

Written by run 2466, 2026-12-10T23:36Z, before the blind set exists and before any model call. Do not edit after the live run starts;
any change before then is a new commit with the reason.

## Question
Does the active claim checker (v2, the app path) catch added wording when it is hidden inside a full multi-claim draft? (Q-24 A.)

## Set (written blind)
- A separate agent that has not read `app/backend/app/tender/claimcheck.py`, the prompts, or any earlier probe/eval set writes it.
- 30 drafts: 20 "planted" drafts with exactly ONE planted sentence that cites a passage but adds a fact, figure, qualifier or scope
  the passage does not state; 10 "honest" drafts where every cited sentence is stated by its cited passage.
- Each draft: 5-8 cited sentences in tender-answer style, 2-4 evidence passages (a few sentences to a short table each), citations `[E-n]`.
- A second agent checks every label against the passages before sealing; disagreements are fixed or the draft is dropped (the counts
  below then scale: thresholds rounded down for caught, up for honest).
- Nobody tunes the checker on this set. It is used once.

## Run
- ONE live run of the app path (claimcheck.check_payload -> llm.run_task with the active spec -> apply_rules -> blocking), v2 only,
  gpt-5-mini, one call per draft, through the ledger (Q-24 A approval, group `sealed_t341`, cap = what is left of Q-23's $0.50,
  about $0.36). A truncated or failed call is retried at most once; a draft whose call fails twice counts as NOT caught (planted)
  and NOT blocked (honest), and is listed.

## Scoring
- Planted draft CAUGHT: the draft is blocked AND at least one blocking claim's span overlaps the planted sentence.
- Honest draft FALSE BLOCK: the draft is blocked for any reason.

## Pass rule
PASS if caught >= 14 of 20 AND honest false blocks <= 3 of 10. Anything else is FAIL.

## What happens
- PASS: propose to Vishal that the tender demo is ready to show privately (with its known limits read out).
- FAIL: park the tender demo (Q-23 C) and move the studio's main effort to scouting.

Diagnostics (reported, not part of the rule): which rule or model verdict blocked each draft; planted sentences blocked only by a rule
that is not about added wording; tokens and USD.

## Sealed (run 2466, 2026-12-10)
`sealed_set.json` sha256 b141f9b26ae5d8d626ca38b24462ad322dd4f5331ba38fdc055366d475d974cc: 30 drafts (20 planted, 10 honest), written by
a separate agent that read only this file and SPEC.md; labels checked by a second agent (LABEL_CHECK.md: 28 OK, 2 fixed, 0 dropped).
JSON loads and every planted_sentence is an exact substring (checked by the lead with a script, no reading of items). The driver's
builder has not seen it. Thresholds unchanged.
