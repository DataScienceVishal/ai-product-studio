# T-447 token budget for a real trial day

Script: `eval/token_budget_t447.py` (run from `app/backend`; reads `eval/ledger.jsonl` and `eval/ledger_q23.jsonl`, no model calls). Figures are gpt-5-mini, settled, successful calls (input + output tokens, reasoning included).

## Measured (confirms the Studio Lead's figures)
| task | calls | mean | p50 | p90 | max | mean in / out |
|---|---|---|---|---|---|---|
| extract | 120 | 5,344 | 5,121 | 7,034 | 7,940 | 2,176 / 3,168 |
| draft | 758 | 3,882 | 3,863 | 4,725 | 5,793 | 2,960 / 923 |
| claimcheck | 1,040 | 2,582 | 1,885 | 5,033 | 8,274 | 1,228 / 1,354 |

A 9-question S04 pack (2 extract calls, 1 draft per question, 1.4 check calls per draft) is 10.7k + 34.9k + 32.5k = **78.2k settled tokens**; one question drafted and checked is about 7.5k.

## Settled-token view (ignores reservations)
- One trial tenant (30,000 a day): after extraction about **2 questions drafted and checked** (4 if only drafted).
- Studio trial pool (98,000 x 0.5 = 49,000 a day, shared by every trial tenant): about 5 drafted and checked (9 drafted only), and only if no other trial user ran that day.
- Whole global cap (98,000): about 11 questions, all tenants together.

## Reservation view (this is what actually binds)
`reserve()` refuses a call when settled-used + that call's hold exceeds a cap, and the hold is the upper bound `system bytes + user bytes + max_output_tokens + 1,500 reasoning headroom` (`reservation_estimate`, Azure responses API). Spec caps: extract 6,000, draft 4,000, claimcheck 6,000 output tokens. Hold estimates (user bytes approximated as 4 bytes per settled input token, so these are approximate, an upper-ish bound): extract about 16.2k mean / 19.8k p90; draft about 17.3k / 19.3k; claimcheck about 12.4k / 16.3k.
- Two concurrent draft holds (`ai_calls_per_tenant_at_once` = 2) are about 34.7k, already above 30k.
- Sequential simulation at mean sizes, order extract (2 calls), draft all, then check all: **30,000 cap: extraction, 1 draft, then the second draft is refused (used about 14.6k)**. 45,000: 5 drafted, 0 checked. 49,000 (the pool): 6 drafted, 0 checked. 80,000: 9 drafted, 6 checked. The smallest daily cap that finishes the 9-question pack is **about 89,500**.

## Plain answers
1. Under current defaults a real trial can finish **extraction and about one drafted answer** in a day before a hold is refused (`ai_daily_cap_reached`); by settled tokens alone it would be about two drafted and checked. It cannot draft and check a full 9-question pack.
2. The global trial pool (49,000) limits it further: even one tenant alone could not use more than 49k, and every other trial tenant that day shares it (`ai_trial_pool_reached`, 503). A whole pack needs about 78k settled, 89.5k with holds, so a pack cannot complete inside the pool, and 98k x 31 x $2/M = $6.08 means the global cap cannot be raised without Vishal's approval.
3. Mock and Stripe-test checkout tenants still get the trial allowance (LIMITED_PROVIDERS), so upgrading does not lift it.

## Options (defaults NOT changed; need Vishal)
A. Keep $6.10 and sell the trial as "extract plus 1 to 2 answers", with the demo pack pre-drafted (the Sample pack already is, recorded offline). No cost.
B. Cut the holds, not the spend: tighter `max_output_tokens`/headroom per task (draft 4,000 and claimcheck 6,000 are well above p90 outputs of about 1.5k to 2.5k) and a measured user-bytes bound. Same budget, roughly doubles what fits; needs a re-run of the L3/L4 gates because it touches call parameters.
C. Raise `AI_GLOBAL_DAILY_TOKENS` (the new `TRIAL_AI_DAILY_TOKENS` setting needs a bigger pool too). A one-pack-per-trial day at about 90k each costs about $0.18 a trial at $2/M, so 49k of pool is about half a trial; 10 trials a day is about $1.80 a day, about $56 a month, outside the $6.10 line. Needs approval.
D. Give approved design-partner tenants a paid-style allowance (needs real billing, selling unlock) or run the pilot with the operator setting raised for named tenants' deployment only.

The new operator settings (`TRIAL_AI_DAILY_TOKENS`, `TRIAL_AI_MONTHLY_TOKENS`) make A to C testable without code changes; they default to 30,000 and 100,000 and are refused at start when daily > monthly or daily > the trial pool.
