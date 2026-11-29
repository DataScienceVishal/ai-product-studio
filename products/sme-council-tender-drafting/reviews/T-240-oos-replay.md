# T-240: out-of-sample replay of claim-checker rule 3b on the L2 E2 qa sheet

Offline. No model call, no spend. Nothing under `eval/results/**`, `state/`, ledger or budget touched. Not committed.

## Method
Input: `eval/results/E2.review_sheet.qa.csv`, rows 1-100 (cited rows; 72 qa `supported`, 28 qa A6c `yes`). Per row: draft = the claim text; cited passages = `passage_text` split on the `[E-n] (` headers; each cited sentence span becomes one ClaimItem with model verdict forced `supported`; `claimcheck.apply_rules` run twice, `added_purpose_missing` stubbed off, then on (current code, b5ec9de). Script: scratchpad `oos.py` (same approach as `eval/replay_checker.py`, which needs the L2 run files rather than the sheet). Two quote variants, because the real model quote is not on the sheet:
- S (sentence quote): the passage sentence with the most word overlap with the claim sentence (as T-239 did for rows with no model quote).
- F (full quote): the whole cited text as the quote, which removes quote-scope artefacts from rules 2/3.
Limit: rules 3 and the size rule fire on many qa-supported rows in this harness (S: 32/72, F: 22/72) because of the quote stand-in, so absolute "caught" counts are inflated or deflated by that noise. The 3b delta (on minus off) is quote-independent and is the number to trust.

## (a) A6c `yes` rows (28) caught by rules alone
| Variant | before 3b | after 3b | newly by 3b |
|---|---|---|---|
| S | 12/28 | 13/28 | 1 (row 49) |
| F | 8/28 | 9/28 | 1 (row 49) |

3b catches one of 28 new rows. L3 in-sample: 4 of 6 newly. Out of sample the cues barely transfer.

Row 49: "We will use our pre-vetted relief pool to ensure no post is left uncovered ..." (purpose "to ensure", plus absolute). Caught.

Escapes (F variant, 19 rows; S escapes 15, the difference being rows that the quote artefact flags), by category from the qa notes:
- Purpose, cue not in the list or backed by word presence: 40 ("to manage fatigue"), 46 ("to avoid repeat journeys"), 87 ("correct defects"), 88 ("monitor rectification progress"), 83 (audit scope), 95. Verbs seen: manage, avoid, correct, monitor, "so as to"-style. Cue list has ensure/meet/reduce/protect etc. only.
- Mechanism / use: 61 ("used for reporting"), 63 ("inform rota adjustments": "inform" is a cue only after "feed into"), 95 (checkpoint logs linked to follow-up).
- Absolutes: 11, 14, 48, 98 ("all complete", "no one works unscreened"). No rule exists.
- Altered figures: 31 ("twice daily" for washrooms) caught in S only by a quote artefact; escapes in F. Row 4 ("weeks -10 to -7") caught by existing rules.
- Contradiction: 98 escapes; 4, 31 (S) and 100 are caught by existing rules (negation, figure).
- Added roles, detail or scope: 52, 54, 56, 57, 72, 92 escape.

## (b) False-flag estimate: qa-supported rows newly flagged by 3b
2 of 72 = 0.028 (both variants). Examples (the only two):
1. Row 13: "Emergency first-aid and fire marshal training are also provided to meet site needs [E-8]." qa: E-8 lists both courses. "to meet site needs" is a mild added purpose; arguably a true flag, qa judged it harmless.
2. Row 16: "... checking first payrolls to ensure continuity [E-15]." qa: matches E-15 process. "continuity" is not in E-15; again a mild added purpose.
Fewer than 5 exist. Both are of the form "to meet/ensure + a word not in the passage", so the cost is small but real and not zero. T-239 reported 0 of 94 on L3 rows; combined about 2/166.

## (c) Recommendation
Rule 3b is safe (about 3% false flags, no collateral on E4 per T-239) but weak out of sample: +1 of 28 A6c rows (3.6%). The 28 A6c rows are mostly not the pattern 3b encodes. Rules alone catch 9 to 13 of 28; A6c bar is 0, and a model verdict is needed for the remainder. A freeze plus scored E2/E4 rerun on 3b alone would likely still fail A6c and A5, so it would spend budget to learn what this replay already says. Do more rule work first, in this order of yield: (1) widen the purpose verb list ("to manage/avoid/correct/monitor/improve/minimise/ensure", "so as to", "which allows"); (2) mechanism/use cues ("used to/for", "inform", "compiled monthly"); (3) an absolute cue ("all", "no one", "every", "never", "always", "no post") requiring the word in the passage; (4) a negative-count check against tables (COSHH 76/78 vs "all complete"). Re-replay on this sheet and the L3 sheet, target at least 50% of the 28 caught at under 5% false flags, then freeze.
