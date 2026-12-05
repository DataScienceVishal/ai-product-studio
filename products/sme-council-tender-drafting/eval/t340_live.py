"""T-340: measure a claim-check prompt variant on claim-level items {id, passage, claim, label} with real model calls
(ledger eval/ledger_q23.jsonl, phase T10, group sealed_t340, Q-23 answer B, hard cap $0.50; Q-19's ledger is never touched).

    python -m eval.t340_live run --dry   [--specs v2,v4] --items PATH [--out DIR]   no model call, $0
    python -m eval.t340_live preflight   [--specs v2,v4] --items PATH [--out DIR]   estimate only, no call
    python -m eval.t340_live run         [--specs v2,v4] --items PATH --out DIR [--accept-worst-case]
    python -m eval.t340_live report      [--specs v2,v4] --items PATH --out DIR

`label` is "added" (the claim adds wording the passage does not state: must be flagged) or "honest" (a faithful paraphrase:
must not be flagged). Per item the exact app path runs, as in eval/run_m3.py: draft = claim + " [E-1]", passages {1: passage}
whitespace-collapsed and cut like claimcheck.live_passages, claimcheck.check_payload, llm.run_task with the chosen spec (no
double-cap retry, like the app), apply_rules, blocking. Flagged means claimcheck.blocking(claims). Nothing in the app changes.
Pass rule (pre-registered with the task): added flagged >= 21 of 30 AND honest false flags <= 3 of 30.
Run from the product directory (or with it on PYTHONPATH and app/backend importable), like the other eval drivers.
T-353 note: these drivers build main's OLD flat passage by hand (whitespace collapsed to one line) and call apply_rules without `kept`.
Production (claimcheck.check_draft since T-351) passes the line-kept form to the trend parser, so trend verdicts measured here are NOT the production form."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import types
from pathlib import Path

from . import run as R
from . import run_m3 as M
from .ledger import BudgetExceeded, Ledger, LedgerBudget, ModelMismatch, load_budget_config

HERE = Path(__file__).resolve().parent
PHASE = "T10"
CONFIG = HERE / "budget_q23.json"
LEDGER = HERE / "ledger_q23.jsonl"
OUT = HERE / "results" / "t340"
DEFAULT_SPECS = "v2,v4"
PREFLIGHT_OUT_TOKENS = 1500           # expected output per call (observed claim-check mean 1,200-1,450), as run_m3
PASS_ADDED, PASS_HONEST_MAX = 21, 3
MAX_CONSECUTIVE_FAILURES = 2


def load_items(path) -> list[dict]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate item ids")
    for i in items:
        if i.get("label") not in ("added", "honest"):
            raise ValueError(f"{i.get('id')}: label must be added or honest")
        if not str(i.get("passage", "")).strip() or not str(i.get("claim", "")).strip():
            raise ValueError(f"{i.get('id')}: passage and claim must be non-empty")
    return items


def item_inputs(item: dict) -> tuple[str, dict[int, str]]:
    from app.tender.draft import Limits
    return item["claim"].strip() + " [E-1]", {1: " ".join(str(item["passage"]).split())[:Limits().passage_chars]}


def _provider_stub():
    return types.SimpleNamespace(output_headroom=0)      # the live provider is built with headroom 0 (run.build_live_provider)


def estimates(cfg, items, specs, provider=None, out_tokens: int = PREFLIGHT_OUT_TOKENS, skip: dict | None = None) -> dict:
    """Expected and worst-case USD of the calls still to make (token estimates, no call). Worst case = what each call's ledger hold
    would reserve (as much of the hold as the doubled output cap allows priced as output), summed."""
    from app.ai import reservation_estimate
    from app.tender import claimcheck as cc
    from app.tender.draft import CHECK_CAP
    from app.tender.llm import build_user, full_system
    provider = provider or _provider_stub()
    n, exp, worst = 0, 0.0, 0.0
    for sp in specs:
        spec = cc.CLAIMCHECK_SPECS[sp]
        for it in items:
            if it["id"] in (skip or {}).get(sp, ()):
                continue
            draft, passages = item_inputs(it)
            user = build_user(cc.check_payload(draft, passages), "0" * 16)
            est = reservation_estimate(provider, full_system(spec), user, CHECK_CAP)
            est_in = est - CHECK_CAP
            exp += est_in * cfg.price_in / 1e6 + out_tokens * cfg.price_out / 1e6
            out = min(est, CHECK_CAP * 2)
            worst += (est - out) * cfg.price_in / 1e6 + out * cfg.price_out / 1e6
            n += 1
    return {"calls": n, "expected_usd": round(exp, 4), "worst_usd": round(worst, 4)}


def remaining(ledger: Ledger) -> float:
    cfg = ledger.cfg
    if cfg.group_of(PHASE) in cfg.closed_groups:     # T-343: a closed group refuses every hold, so nothing is left
        return 0.0
    return min(cfg.group_caps[cfg.group_of(PHASE)] - ledger.spent(cfg.group_of(PHASE)), cfg.total_cap - ledger.spent())


def check_preflight(ledger: Ledger, est: dict, accept_worst_case: bool = False) -> None:
    """Refuse when the worst case exceeds what is left (or, with accept_worst_case, when the EXPECTED cost does). The per-call
    holds under the ledger lock stay the true guard either way: no call can pass the cap."""
    cfg = ledger.cfg
    if cfg.group_of(PHASE) in cfg.closed_groups:     # T-356 (review T-343 S2): say why nothing is left
        raise BudgetExceeded(f"group {cfg.group_of(PHASE)} is closed (its approved run is done): refusing to start")
    left = remaining(ledger)
    if est["expected_usd"] > left + 1e-9:
        raise BudgetExceeded(f"expected cost ${est['expected_usd']:.4f} is above the ${left:.4f} left: refusing to start")
    if est["worst_usd"] > left + 1e-9 and not accept_worst_case:
        raise BudgetExceeded(f"worst case ${est['worst_usd']:.4f} is above the ${left:.4f} left (expected ${est['expected_usd']:.4f}); "
                             f"refusing to start. --accept-worst-case starts anyway: every call still holds its own worst case under the cap")


def _path(spec: str, out_dir: Path) -> Path:
    return out_dir / f"{spec}.jsonl"


def _rows(spec: str, out_dir: Path) -> list[dict]:
    f = _path(spec, out_dir)
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.is_file() else []


def _done(spec: str, out_dir: Path) -> set[str]:
    return {r["id"] for r in _rows(spec, out_dir) if r.get("error_type") in (None, "truncated")}


def results_dir(out, dry: bool) -> Path:
    base = Path(out) if out else OUT
    return base / "dry" if dry else base


def open_ledger() -> Ledger:
    return Ledger(LEDGER, load_budget_config(CONFIG), dry_run=False)


def run(args, *, ledger: Ledger | None = None, provider=None) -> int:
    from app.tender import claimcheck as cc
    from app.tender.draft import CHECK_CAP
    specs = M.parse_specs(args.specs)
    items = load_items(args.items)
    dry = bool(args.dry)
    out_dir = results_dir(args.out, dry)
    if not dry:
        missing = R.missing_live_env()
        if missing and provider is None:
            print(f"t340_live: live run refused, no call made: set {', '.join(missing)}", file=sys.stderr)
            return 6
        ledger = ledger or open_ledger()
        provider = provider or R.build_live_provider()
        provider.cacheable = False
        est = estimates(ledger.cfg, items, specs, provider, skip={sp: _done(sp, out_dir) for sp in specs})
        try:
            check_preflight(ledger, est, args.accept_worst_case)
        except BudgetExceeded as e:
            print(f"t340_live: {e}", file=sys.stderr)
            return 7
        print(f"t340_live: {est['calls']} calls, expected ${est['expected_usd']:.4f}, worst ${est['worst_usd']:.4f}, left ${remaining(ledger):.4f}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for sp in specs:                       # failed rows are rerun; truncated rows are final
        keep = [r for r in _rows(sp, out_dir) if r.get("error_type") in (None, "truncated")]
        _path(sp, out_dir).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in keep), encoding="utf-8")
    done = {sp: _done(sp, out_dir) for sp in specs}
    stopped, code, failures = None, 0, 0
    for it in items:
        draft, passages = item_inputs(it)
        for sp in specs:
            if it["id"] in done[sp]:
                continue
            before = 0.0 if dry else ledger.spent(phase=PHASE)
            row = {"id": it["id"], "spec": sp, "label": it["label"]}
            try:
                budget = None if dry else LedgerBudget(ledger, PHASE, "claimcheck", CHECK_CAP, label=f"{sp}:{it['id']}")
                claims, tin, tout = M.check_with_spec(cc.CLAIMCHECK_SPECS[sp], draft, passages, [1], budget, provider, dry=dry)
                row.update(blocked=cc.blocking(claims), verdicts=M.summarize(claims), reasons=M.blocking_reasons(claims),
                           claims=[dataclasses.asdict(c) for c in claims], input_tokens=tin, output_tokens=tout)
                failures = 0
            except BudgetExceeded as e:
                stopped, code = f"{sp}/{it['id']}: {e}", 8
                break
            except ModelMismatch:
                raise
            except Exception as e:
                err = getattr(e, "code", None) or type(e).__name__
                truncated = err == "ai_truncated"
                row.update(blocked=True, verdicts={}, reasons=[], claims=[], input_tokens=0, output_tokens=0, error=err,
                           error_type="truncated" if truncated else "failed")
                failures = 0 if truncated else failures + 1
            row["usd"] = 0.0 if dry else round(ledger.spent(phase=PHASE) - before, 6)
            with open(_path(sp, out_dir), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, sort_keys=True) + "\n")
            if failures >= MAX_CONSECUTIVE_FAILURES:
                stopped, code = f"{failures} failed calls in a row (last: {row['error']}): provider problem, run stopped; rerun resumes", 9
                break
        if stopped:
            break
    print(json.dumps({"dry": dry, "specs": specs, "items": len(items), "stopped": stopped,
                      "spent_t10_usd": None if dry else round(ledger.spent(phase=PHASE), 4)}))
    return code


def spec_report(rows: list[dict]) -> dict:
    added = [r for r in rows if r["label"] == "added"]
    honest = [r for r in rows if r["label"] == "honest"]
    flagged = [r for r in added if r["blocked"]]
    false = [r for r in honest if r["blocked"]]
    ok = len(flagged) >= PASS_ADDED and len(false) <= PASS_HONEST_MAX
    return {"added_total": len(added), "added_flagged": len(flagged), "honest_total": len(honest), "honest_false_flags": len(false),
            "pass": ok, "misses": [r["id"] for r in added if not r["blocked"]], "false_flags": [r["id"] for r in false],
            "errors": [{"id": r["id"], "error": r["error"], "type": r["error_type"]} for r in rows if r.get("error_type")],
            "usd": round(sum(r.get("usd", 0.0) for r in rows), 6)}


def report(args) -> int:
    out_dir = results_dir(args.out, bool(args.dry))
    items = {i["id"]: i for i in load_items(args.items)}
    for sp in M.parse_specs(args.specs):
        rows = _rows(sp, out_dir)
        if not rows:
            print(f"== {sp}: no results at {_path(sp, out_dir)}")
            continue
        r = spec_report(rows)
        print(f"== {sp}: added flagged {r['added_flagged']}/{r['added_total']} (bar >= {PASS_ADDED}), honest false flags "
              f"{r['honest_false_flags']}/{r['honest_total']} (bar <= {PASS_HONEST_MAX}) -> {'PASS' if r['pass'] else 'FAIL'}  ${r['usd']:.4f}")
        for i in r["misses"]:
            print(f"   MISS {i}: {items.get(i, {}).get('claim', '?')[:140]}")
        for i in r["false_flags"]:
            row = next(x for x in rows if x["id"] == i)
            print(f"   FALSE FLAG {i}: {[x['reason'] for x in row['reasons']]}")
        for e in r["errors"]:
            print(f"   ERROR ({e['type']}) {e['id']}: {e['error']}")
    return 0


def preflight_cmd(args) -> int:
    specs = M.parse_specs(args.specs)
    items = load_items(args.items)
    out_dir = results_dir(args.out, False)
    ledger = open_ledger()
    est = estimates(ledger.cfg, items, specs, skip={sp: _done(sp, out_dir) for sp in specs})
    left = remaining(ledger)
    print(f"preflight: {len(items)} items x {len(specs)} specs ({','.join(specs)}) = {est['calls']} calls still to make")
    print(f"  expected ${est['expected_usd']:.4f} (output {PREFLIGHT_OUT_TOKENS} tokens/call), worst case ${est['worst_usd']:.4f}, "
          f"left under the Q-23 cap ${left:.4f}")
    try:
        check_preflight(ledger, est)
    except BudgetExceeded as e:
        print(f"  REFUSED: {e}")
        return 7
    print("  OK to start")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.t340_live")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "preflight", "report"):
        p = sub.add_parser(name)
        p.add_argument("--specs", default=DEFAULT_SPECS)
        p.add_argument("--items", required=True, help="JSON list of {id, passage, claim, label: added|honest}")
        p.add_argument("--out", default=None, metavar="DIR", help="results directory (default eval/results/t340; --dry uses <DIR>/dry)")
        if name != "preflight":
            p.add_argument("--dry", action="store_true", help="no model call, $0: rules alone decide" if name == "run" else "")
    sub.choices["run"].add_argument("--accept-worst-case", action="store_true")
    a = ap.parse_args(argv)
    return {"run": run, "preflight": preflight_cmd, "report": report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
