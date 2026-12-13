# T-448 proposal: AI token caps so one real 9-question pack can finish

Status: proposal, no code or setting changed. Needs Vishal (spend). To be sent only after Q-26 (deploy the demo to Azure) is answered.

## In plain English
1. Today's caps (trial 30,000 a day, trial pool 49,000, global 98,000) cannot finish a 9-question pack: extraction and about one draft, then a hold is refused.
2. A pack really costs about **$0.075** (gpt-5-mini is $0.25/M in, $2.00/M out), not $0.16. T-447 priced every token at $2/M.
3. The cost guard prices every token at the output price, so it reports $0.156 a pack. That is deliberately worst case.
4. A pack needs a daily cap of about 89,500, because the reservation hold, not spend, binds. 98,000 already covers that, so **no new spend is needed for a private demo**: change settings only.
5. Recommended: Option C, a private-demo override. Worst case stays $6.08 a month (inside the $6.10 line). Expected use is well under $1.

## Verified arithmetic
Per pack, using T-447 means (extract 2 calls 2,176 in / 3,168 out; draft 9 calls 2,960 / 923; claim check 12.6 calls 1,228 / 1,354):

| part | input tokens | output tokens |
|---|---|---|
| extract | 4,352 | 6,336 |
| draft | 26,640 | 8,307 |
| claim check | 15,473 | 17,060 |
| **pack** | **46,465** | **31,703** (total 78,168) |

- Real cost: 46,465 x $0.25/M = $0.0116, plus 31,703 x $2.00/M = $0.0634, so **$0.0750** (blended about $0.96/M).
- Guard price: 78,168 x $2.00/M = **$0.156** (T-447's $0.16 is the guard figure, not the real cost).
- How the code converts tokens to dollars (`app/aicost.py`): `monthly_cost = AI_GLOBAL_DAILY_TOKENS x 31 x price / 1,000,000`, where price is the table figure for the deployment (gpt-5-mini = 2.00). The file says each figure is the **output price, a worst-case price for every token**, not a blend. It is checked at start-up (`config.py`) and by `infra/cost-guard.sh` against `AI_MONTHLY_BUDGET_USD` (default 6.10). 98,000 x 31 x 2 / 1M = $6.076. The largest allowed cap at $6.10 is 98,387.
- There is no monthly global token cap: the only global bound is the daily cap, so worst case = daily x 31 days. `TRIAL_AI_MONTHLY_TOKENS` bounds one tenant, not the studio.
- Holds (`ai.py` `reserve()`): refused if settled-used today + hold > cap, with hold = system bytes + user bytes + max_output_tokens + 1,500. A pack's 78.2k settled plus the last hold (about 11k) gives the 89.5k floor. Trial calls must pass three tests: tenant daily cap, trial pool (`AI_GLOBAL_DAILY_TOKENS x AI_TRIAL_SHARE`), then global cap.
- Option B caveat (my estimate, not measured): shrinking `max_output_tokens` only shrinks the final hold (about 11k to about 9k), so the pack floor drops to roughly 87k, not to 78k. B helps partial packs and concurrent holds much more than a full pack.

## Options
Expected = cap used every day at the real in/out mix (about $0.96/M). Worst = cap used every day at $2.00/M x 31 days.

| | A. Keep current | B. Tighter holds only | C. Private-demo override (recommended) | D. Public trial sized for 3 packs a day |
|---|---|---|---|---|
| `AI_GLOBAL_DAILY_TOKENS` | 98,000 | 98,000 | 98,000 | 270,000 |
| `AI_TRIAL_SHARE` | 0.5 (pool 49,000) | 0.5 | **1.0** (pool 98,000) | 1.0 |
| `TRIAL_AI_DAILY_TOKENS` | 30,000 | 30,000 | **90,000** | 90,000 |
| `TRIAL_AI_MONTHLY_TOKENS` | 100,000 | 100,000 | **180,000** (2 packs per tenant) | 180,000 |
| `AI_MONTHLY_BUDGET_USD` | 6.10 | 6.10 | 6.10 | 17.00 |
| code or gate change | none | `max_output_tokens`; L3/L4 gates re-run | none (env only) | none (env only) |
| cost per pack (real / guard) | 0.075 / 0.156 | same | same | same |
| **worst-case month** | $6.08 | $6.08 | **$6.08** | $16.74 |
| expected month, cap fully used daily | $2.91 | $2.91 | $2.91 | $8.03 |
| realistic month (about 10 packs) | about $0.75 | about $0.75 | about $0.75 | about $0.75 per 10 packs |
| what a trial user can do | extract plus 1 draft, then refused | still no full pack inside the 49k pool | one full 9-question pack a day (holds fit 90k); a second tenant the same day gets about 8k left | up to 3 full packs a day across all trials |
| new spend needing approval | none | none | none | up to $16.74 worst case, $10.64 above the $6.10 line |

Notes on C: with the pool at 100% of global, trials can use the whole day's budget and starve paid tenants, so C is for a private demo deployment only (no paying tenants yet; selling is locked). Revert to the defaults afterwards. Settings are checked at start: daily (90,000) must not exceed monthly (180,000) or the pool (98,000); both hold.
Notes on D: against the $80 credit, about $21 is already used on models, leaving about $59. D's worst case ($16.74) is 28% of that and sits on top of infrastructure in `state/BUDGET.md` (for example ACR $5.07 a month, Postgres $0 to $18.13). Expected $8.03 is a ceiling only if three packs run every day for 31 days.

## Recommendation
**Option C**, for the private demo deployment only. It finishes a real pack inside the approved $6.10 line (worst case $6.08, expected well under $1 for a few demo packs), so it needs no new money, only an operator decision to run the demo with these env values. Keep the default caps for any public trial. Do B later if public trial capacity is wanted, and D only with a real trial-demand signal after selling unlocks.

## Question for Vishal (send after Q-26 is answered; spend, so no default)
**Q-?: For the private demo on Azure, which AI token caps should we run?**
- A. Keep today's caps. The live demo shows extraction plus about one drafted answer; the full pack is shown from the pre-drafted Sample pack. Cost: $0 extra, worst case $6.08 a month.
- **B. (recommended) Raise the caps for the private demo only**: global 98,000 a day, trial share 100%, trial 90,000 a day and 180,000 a month. One full real 9-question pack a day. Cost: no new spend, worst case $6.08 a month, about $0.075 a pack. Revert before any public trial.
- C. Public trial sized for 3 packs a day: global 270,000 a day, AI budget raised to $17 a month. Worst case $16.74 a month (about $10.64 above the approved line), expected about $8.
- What happens without an answer: nothing changes. The deployment keeps today's caps (option A), and the studio works on other tasks.
