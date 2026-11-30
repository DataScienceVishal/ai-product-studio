# T-241: wider claim-checker cues, offline replay (tune rows 1-50, held-out rows 51-100)

Offline. No model call, no spend. `eval/results/**`, `state/`, ledger, budget, prompt specs and SHAs untouched. Code: `app/backend/app/tender/claimcheck.py` (cues, stemmer). Script: `eval/replay_sheet.py` (new, deterministic; method as in T-240: sheet rows 1-100, model verdict forced `supported`, quote variants S = best-overlap passage sentence and F = whole cited text; rule sets base = 3b off, t239 = T-239 cues, t241 = current). Tests: `tests/test_tender_claimcheck_t241.py` (positives and backed-cue negatives for every family, absolutes, stemmer).

## What changed
1. Purpose: `to manage|avoid|correct|monitor|improve|minimise|maximise|mitigate|speed up|lower|boost|strengthen|enhance|detect`, `so as to`, `aimed at`, `which allows|enables|helps|lets|ensures`, `allowing|enabling us/staff ... to`. Same clause rule as 3b: flags when a content word of the clause is in no cited passage. Weak verbs (`maintain`, `support`, `identify`, `help`, `track`, `control`, `limit`...) were tried after "to" and removed on the tune rows: they flagged qa-accepted stock phrases (rows 17, 19, 38: "to support career progression", "to identify trends", "to maintain assurance"). They still count after "so as to", "aimed at", "which allows".
2. Mechanism/use: `used to/for <clause>`; `inform(s/ed)` (backed by inform/feed/fed); `linked/links/tied to` (backed by link, tie, connect, relate, correspond); `compiled monthly|weekly|...` (backed by compile, produce, prepare, report, generate, issue, summarise, collate).
3. Absolutes (`absolute_missing`): all/every/each + noun, always, never, none, no one, `no <noun> is/are/left ...`. Quoted phrases of the claim are ignored; "at/after/above all", "all other", "each January", "every 6 months" are not absolutes. A positive absolute is backed when an equivalent (all, every, each, always, entire, whole, throughout) is within 10 words of the claim's noun in the cited passages, or the passages hold a full count ("16 of 16", "102/102", "100%"); "always" needs the word or an equivalent anywhere; a negative absolute needs a negator within 8 words of the noun (or never/none/no one anywhere).
4. T-239 nits: `_stem` keeps -s after u/i/s whole (status, bus, analysis) and drops -es after s/x/ch/sh/u (statuses -> status, buses -> bus, use/uses -> us). The 0.5 s timing test is now a ratio test (4x input must cost under 10x the time, best of three, and under 5 s).

## Numbers (L2 sheet, 28 A6c `yes` rows, 72 qa-supported rows)
| Set | Variant | A6c caught base | t239 | t241 | New A6c vs t239 | New flags on qa-supported vs t239 |
|---|---|---|---|---|---|---|
| tune (1-50: 11 A6c, 39 supp) | S | 4/11 | 5/11 | 9/11 | 4 | 0/39 |
| tune | F | 4/11 | 5/11 | 9/11 | 4 | 0/39 |
| held-out (51-100: 17 A6c, 33 supp) | S | 4/17 | 4/17 | 7/17 | 3 | 3/33 |
| held-out | F | 4/17 | 4/17 | 7/17 | 3 | 2/33 |
| all | S | 8/28 | 9/28 | **16/28 (57%)** | 7 | 3/72 (4.2%) |
| all | F | 8/28 | 9/28 | **16/28 (57%)** | 7 | 2/72 (2.8%) |

Held-out is the honest figure: 7/17 = 41% (tune 9/11 = 82%, tuned on). Against the base (rules without any 3b), t241 adds 5 (S) / 4 (F) of 72 qa-supported rows = 6.9% / 5.6%, which includes the 2 that T-239's own cues already flagged (T-240 rows 13 and 16). Against T-239 (the previous state) the increment is under 5%. Base numbers are lower than T-240's because base here excludes 3b and the stemmer changed.

Target (>= 50% of 28 at < 5% new false flags): met on the whole sheet (57%, 2.8 to 4.2% over T-239), not met on the held-out half alone (41%). One more A6c row (98, "All supervisors ... complete induction") was caught by the absolute cue before the "16 of 16"/"100%" equivalent was added for E4 and is now backed by a full count in its passage; qa judged it contradicted (COSHH 76/78), which needs a negative-count check (not done).

Rows newly flagged on qa-supported rows (all three are held-out, not used for tuning): row 51 (S), row 62 "Using data to improve performance" (S, F), row 75 "... used to plan daily tasks" (S, F). Each adds a mild purpose; qa judged them harmless.

Still escaping (A6c): altered figures (31 "twice daily" washrooms, 4), contradictions (98), added roles/detail/scope (41, 52, 54, 57, 72, 92 partly), and purposes with other verbs. Those need the model verdict or a count check.

## L3 sheet (94 qa-supported rows, 6 A6c rows)
New flags vs T-239: 0/94 (both variants). A6c 6/6 caught (unchanged from T-239).

## A6a and E4 (L3 E4 replay, `eval/replay_checker.py` with RESULTS = eval/results/L3, as T-239)
A6a 40/40 before and after. E4 false-flag 10/130 = 0.0769 (T-239: 10/130; bar 0.15). A first version of the absolute cue flagged two E4 claims (F13, F04 "All 16 security officers hold front-line licences", passage "16 of 16" style); the full-count equivalent fixed both.

Limits: tuned on L2 rows 1-50; quote variants stand in for the real model quote; "caught" counts include rule 2/3 noise from the quote stand-in. A freeze should still be followed by a scored E2/E4 rerun.
