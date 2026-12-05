# T-340 build: claimcheck v4 (inactive), Q-23 ledger path, live driver

No model call was made; Q-19 and Q-23 ledgers untouched (eval/ledger_q23.jsonl is empty). eval/probes/T-340 and T-339 were not read.

## What
- `CLAIMCHECK_SPEC_V4` in `app/backend/app/tender/claimcheck.py`: the v2 text plus one instruction before "Do not skip a claim...": check clause by clause that every scope noun, quantity word (all, every, any, always, each, entire), method or mechanism, purpose ("to ...", "so that ...") and commitment or promise is stated in the quote; if not, verdict unsupported, reason starting `added: <the words>`. Generic, no word lists. Size assert kept; in `CLAIMCHECK_SPECS`. Active spec is still v2 (text untouched; SHA `cdfda5647c84a8b006d73920ab334cd83e627a42cdd4b68c70705320bf84299a` pinned in a new test; freeze gate clean).
- `eval/ledger.py`: an `APPROVALS` table keyed by question id (Q-19: answer A, 6.00, the existing groups and closed set; Q-23: answer B, 0.50, group sealed_t340, nothing closed). `load_budget_config` looks the config's `approved_by` up there; Q-19 behaviour and messages are the same, its L4 preflight checks run only for Q-19. Same hold/settle under flock; the Q-23 ledger is a separate file, so its total cap 0.50 is enforced per hold.
- `eval/budget_q23.json` (Q-23 B, gpt-5-mini, same prices, one group sealed_t340, phase T10) and `eval/ledger_q23.jsonl`.
- `eval/t340_live.py`: same app path as eval/run_m3.py (check_payload, llm.run_task via run_m3.check_with_spec, apply_rules, blocking) on items `{id, passage, claim, label: added|honest}`; draft = claim + " [E-1]", passages {1: passage} collapsed and cut to Limits().passage_chars.

## Run the driver (from app/backend, PYTHONPATH=<product root>:.)
```
python -m eval.t340_live preflight --items ITEMS.json
python -m eval.t340_live run --dry --items ITEMS.json --out DIR          # $0, no call
python -m eval.t340_live run --specs v2,v4 --items ITEMS.json --out DIR [--accept-worst-case]
python -m eval.t340_live report --specs v2,v4 --items ITEMS.json --out DIR
```
A live run needs the Azure env (run.LIVE_ENV) and refuses (exit 6) without it. Preflight refuses (exit 7) when worst case is above what is left; `--accept-worst-case` then only requires the EXPECTED cost to fit (each call still holds its own worst case under the cap, so the cap cannot be passed). Report prints per spec added flagged x/30 (bar >= 21), honest false flags y/30 (bar <= 3), PASS/FAIL and the misses.

## Preflight, 60 items x 2 specs (eval/probes/T-340-dev/items.json, invented, not the blind set)
120 calls: expected $0.3999 (1,500 output tokens per call), worst case $1.7594 (sum of per-call holds), left $0.5000. Plain `preflight` REFUSES on the worst case; the run needs `--accept-worst-case` (expected 0.40 fits). Decision for the reviewer: expected 0.40 leaves little slack against 0.50 if v4 answers run longer; a v4-only run (60 calls, about $0.20) is the cheaper option.

## Tests
Offline, scripted model: `test_tender_claimcheck_t340.py` (v4 registered and small, instruction text, v2 SHA pinned, check_draft sends v2 not v4, an `added:` unsupported verdict blocks exactly like a plain unsupported one and through the full harness path, honest supported exports) and `test_eval_ledger_q23.py` (loads only when Q-23 is answered B, edited configs cannot raise the cap, holds refuse over 0.50, settle frees holds, Q-19 config unchanged, dry run writes nothing). The t262p2 registry test now expects v2, v3, v4.
Full-suite result: see below.

## Live result (run 6bfe, 2026-12-05T02:46-03:00Z, blind set eval/probes/T-340 SHA 6134faf4..., ledger eval/ledger_q23.jsonl phase T10)
- v4 (candidate): added flagged 30/30, honest false flags 5/30 -> **FAIL** the pre-registered bar (<=3). One item (T340-29, added) failed with ai_unavailable and was charged worst case. Spend $0.0736.
- v2 (active, diagnostic baseline, not a candidate): added flagged 30/30, honest false flags 3/30 -> meets the bar. Spend $0.0621.
- Total Q-23 spend $0.1357 of $0.50.
- v4's extra honest flags: T340-52 ('added: our' on a passive->active rewording) and T340-59 (model coverage gap). Shared with v2: T340-16, T340-56 (name rule on 'RIDDOR-reportable', "Bedford's"), T340-24 (figure rule on '46 employees').
- Reading: in a one-claim draft the active v2 model already catches added wording. The L4 misses (3/11) happen inside full multi-claim drafts, so the next test, if any, must put the added wording inside realistic full drafts. v4 stays inactive and is not proposed for the freeze. Set T-340 is spent.
