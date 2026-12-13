# Limits sheet: tender drafting assistant (PRIVATE demo, selling locked, no price)

Read this out or hand it over with the demo. Status 2026-12-11. All tests used made-up tenders and a made-up firm (`EVAL.md` amendment 2026-11-28).

## What it catches
- Planted wrong facts (numbers, clients, accreditations, dates): 40 of 40 in the scored test (`EVAL.md` "Results (L4)").
- One added sentence hidden in a whole draft: 18 of 20 caught, and 0 of 10 honest drafts blocked. Blind, sealed, run once, bar 14 of 20 and 3 of 10 (`eval/t341/PREREG.md`; `eval/results/t341/v2.jsonl`; `state/DECISIONS.md` line 1267).
- "Caught" means the draft is blocked or the sentence needs a named person to attest it (`DESIGN.md` 4.5).

## What it misses
- The 2 missed in the 20-draft test (`eval/t341/sealed_set.json`, D08 and D12):
  - Widened scope: "recyclables and food waste rounds" where the evidence covers only recyclables.
  - An added absolute: "Absence cover is always arranged" where the evidence says no "always".
- Earlier full-draft run (L4): of 11 added-purpose or added-scope sentences, 3 flagged and 8 passed as supported (`EVAL.md` amendment 2026-12-04 item 3). T-341 was a different, smaller set and does not erase this.
- The drafter itself: 10 of 100 sampled cited claims added unsupported content; gap marker on 18 of 30 trap questions; sub-parts of multi-part questions can be skipped silently (`EVAL.md` "Results (L4)").
- Small test: 20 planted and 10 honest drafts of 5 to 8 sentences each (`PREREG.md`). Not proof of a rate.
- Search can miss the right evidence: recall about 0.74 at 8 passages (lower at the 6 the app shows) against a 0.8 target (`eval/results/retrieval_heldout.json`).

## Open low-priority classes (open todo items for this product, `state/BOARD.md`)
Each is a known edge in the rule checks. Some let an invented claim through, some block an honest one.
- Tables with years, financial-year labels, signs and units (for example "min" or "hr" not read as time units).
- Plan versus actual wording ("the target was 342" read as a result).
- Trend phrasing such as "rose from X to Y".
- Look-alike or invisible characters inside words.
- Role nouns and negations ("12 site supervisors" against an Employees column; "haven't let training lapse").
- Very long claims make the rule check slow; it gives up after 10 seconds and blocks (`claimcheck.py` `apply_rules_guarded`, line 4926).

## Fails closed: honest sentences can be blocked
- Anything not supported blocks export, including sentences the check could not read (`claimcheck.py` `blocking`, line 4871; rules crash or time-out marks the sentence not checked, `apply_rules_guarded`, line 4926).
- Earlier honest tests blocked 7 to 11 of about 15 drafts on four sets (`EVAL.md` amendment 2026-12-03). The L4 false-flag rate was 15 of 130 genuine claims (0.115) and 34 of 45 drafts had at least one flagged sentence (`EVAL.md` "Results (L4)"; `gtm/SALES-SHEET.md`).
- 0 of 10 in T-341 was on simple, short drafts. Do not promise it.
- Fix route: edit or delete the sentence; the owner may attest an `unsupported` one. `contradicted` and `unchecked` sentences can never be attested (`DESIGN.md` 4.5).

## The sample pack stops before export
- The sample pack ("Try with sample data") stops at sign-off: 4 questions are undrafted (4.4(b), 4.5, 4.6, 4.8) and 2 drafts are blocked (4.2(a), 4.3). Sign-off is refused until every question is answered and nothing blocks, and "Export Word document" appears only after sign-off.
- So export cannot be shown from sample data. Showing it needs live drafting on the undrafted questions (metered, not offline) or a real-pack run. Its drafts and checks are recorded with a scripted stand-in, not live AI, and the app says so (banner and Draft page label) (`app/backend/app/tender/sample/recorded_s04.json`, `reviews/T-394-check.md`).

## What the user must still do
- Read every answer against its source before signing; the tool is not zero risk (`gtm/SALES-SHEET.md`).
- The account owner signs off and states the firm, not the software, is responsible for every statement (`gate.py` lines 44 to 46).
- Remove `[E-n]` markers and any gap markers before submission (same statement).
- Submit the bid themselves; the tool never submits, never says a bid is compliant, does not read scanned PDFs (`gtm/SALES-SHEET.md`).

Not in this demo: a price, real-tender results, deployment to Azure, real email (`EVAL.md` amendment 2026-12-04 item 6).
