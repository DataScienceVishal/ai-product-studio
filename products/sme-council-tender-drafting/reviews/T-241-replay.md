# T-241: wider claim-checker cues, offline replay (tune rows 1-50, held-out rows 51-100)

Offline. No model call, no spend. `eval/results/**`, `state/`, ledger, budget, prompt specs and SHAs untouched. Code: `app/backend/app/tender/claimcheck.py` (cues, stemmer). Script: `eval/replay_sheet.py` (new, deterministic; method as in T-240: sheet rows 1-100, model verdict forced `supported`, quote variants S = best-overlap passage sentence and F = whole cited text; rule sets base = 3b off, t239 = T-239 cues, t241 = current). Tests: `tests/test_tender_claimcheck_t241.py` (positives and backed-cue negatives for every family, absolutes, stemmer).

## What changed
1. Purpose: `to manage|avoid|correct|monitor|improve|minimise|maximise|mitigate|speed up|lower|boost|strengthen|enhance|detect`, `so as to`, `aimed at`, `which allows|enables|helps|lets|ensures`, `allowing|enabling us/staff ... to`. Same clause rule as 3b: flags when a content word of the clause is in no cited passage. Weak verbs (`maintain`, `support`, `identify`, `help`, `track`, `control`, `limit`...) were tried after "to" and removed on the tune rows: they flagged qa-accepted stock phrases (rows 17, 19, 38: "to support career progression", "to identify trends", "to maintain assurance"). They still count after "so as to", "aimed at", "which allows".
2. Mechanism/use: `used to/for <clause>`; `inform(s/ed)` (backed by inform/feed/fed); `linked/links/tied to` (backed by link, tie, connect, relate, correspond); `compiled monthly|weekly|...` (backed by compile, produce, prepare, report, generate, issue, summarise, collate).
3. Absolutes (`absolute_missing`): all/every/each + noun, always, never, none, no one, `no <noun> is/are/left ...`. Quoted phrases of the claim are ignored; "at/after/above all", "all other", "each January", "every 6 months" are not absolutes. A positive absolute is backed when an equivalent (all, every, each, always, entire, whole, throughout) is within 10 words of the claim's noun in the cited passages, or the passages hold a full count ("16 of 16", "102/102", "100%"); "always" needs the word or an equivalent anywhere; a negative absolute needs a negator within 8 words of the noun (or never/none/no one anywhere).
4. T-239 nits: `_stem` keeps -s after u/i/s whole (status, bus, analysis) and drops -es after s/x/ch/sh/u (statuses -> status, buses -> bus, use/uses -> us). The 0.5 s timing test is now a ratio test (4x input must cost under 10x the time, best of three, and under 5 s).

## Review fixes (T-241-review.md, CHANGES)
- Absolute cue no longer flags "All operatives ... receive induction" when the passage row reads `| Induction | All 102 | 102 / 102 | 100% |`: an equivalent of "all" (word or full count) in the same table row or sentence that shares a content word with the claim backs it. The "102 / 102" form is read (it leaves two equal numbers after tokenising; `n of n` and `100%` too). The two L3 E2 flags the reviewer found are gone.
- Number words (one..twelve, a/an, few, several, other) after every/each are frequencies like digits ("every six months", "every two weeks").
- `absolute_missing` reads a bounded window per match (120 characters after, 16 before): linear; ratio test added. Also: "one" only backs never/none next to a negator; digit 0 backs "no <noun>".

## IMPORTANT: no clean held-out
Rows 51-100 are NOT held out. T-240 catalogued the escapes on all 28 A6c rows (including rows 61, 63, 95 in the 51-100 half) and recommended this cue list, whose families ("used for", "inform", "linked to", "compiled monthly") come from those rows. The tune/held split below shows where the code was tuned, not out-of-sample performance. All L2 figures are in-sample. The out-of-sample gain of this change is unknown and probably near zero; a real read needs an unseen sheet (the next scored run). The T-240-style escape catalogue must be kept to tune rows next time.

## Numbers (L2 sheet, 28 A6c `yes` rows, 72 qa-supported rows; all in-sample)
Rule sets: base = 3b off; t239 = level-1 cues but run with the new stemmer (not byte-identical to T-239 code); t241 = current. Quote variants S/F stand in for the real model quote.
| Set | Variant | A6c caught base | t239 | t241 | New A6c vs t239 | New flags on qa-supported vs t239 |
|---|---|---|---|---|---|---|
| rows 1-50 (tuned on; 11 A6c, 39 supp) | S and F | 4/11 | 5/11 | 8/11 | 3 | 0/39 |
| rows 51-100 (17 A6c, 33 supp; contaminated) | S and F | 4/17 | 4/17 | 6/17 | 2 | 2/33 |
| all | S and F | 8/28 | 9/28 | 14/28 (50%) | 5 | 2/72 (2.8%) |

Total flag rate among the 72 qa-supported rows under t241: 20/72 (S), 26/72 (F), mostly quote-stand-in noise already present in base (16 and 22). Target (>= 50% of 28 at < 5% new false flags): met exactly on the whole sheet, in-sample only. The previous 16/28 included two catches that were artefacts (row 92 "every six", row 11's induction "all" while qa's reason is COSHH 76/78).

New flags on qa-supported rows (rows 51 and 62 or 75 area, all in rows 51-100; each a mild added purpose that qa judged harmless): row 62 "Using data to improve performance", row 75 "... used to plan daily tasks".

Still escaping: altered figures (4, 31), contradiction (98: 76/78 needs a negative-count check), added roles/detail/scope (41, 52, 54, 57, 72, 92), other purpose verbs.

## L3 sheet (94 qa-supported rows, 6 A6c rows)
New flags vs T-239: 0/94 (both variants). A6c 6/6 caught (unchanged from T-239).

## A6a and E4 (L3 E4 replay, `eval/replay_checker.py` with RESULTS = eval/results/L3, as T-239)
A6a 40/40 before and after. E4 false-flag 10/130 = 0.0769 (T-239: 10/130; bar 0.15). A first version of the absolute cue flagged two E4 claims (F13, F04 "All 16 security officers hold front-line licences"); the full-count equivalent fixed both.

replay_checker E2 on L3 (45 drafts, 505 claims, scenario A): flags 47 (T-239 cues, level 1) to 47 (T-241), drafts with zero flags 21 to 21: delta 0. (Before the review fixes the delta was +2, both false: S01 2.2(a) and S09 2.2 "all 102 operatives", E-8 table row `All 102 | 102 / 102 | 100%`; the fix removed them.)

Limits: tuned on L2 rows 1-50; quote variants stand in for the real model quote; "caught" counts include rule 2/3 noise from the quote stand-in. A freeze should still be followed by a scored E2/E4 rerun.
