"""T-262 part 3: measure the claim-check export gate on draft-level probes with real model calls (ledger phase T8, group sealed_m3).

    python -m eval.run_m3 run [--specs v2,v3] [--probes eval/probes/T-262p3/probes.json] [--dry]
    python -m eval.run_m3 report [--specs v2,v3]

Run from `app/backend` with the product root on PYTHONPATH (or from the product directory), like the other eval drivers.

For each probe and spec the exact app path runs: the passages named by `passage_ids` (keys of eval/replay_data/library_passages.json) are
treated as the retrieved and live passages, whitespace-collapsed and cut like claimcheck.live_passages, `claimcheck.check_payload` builds
the payload, `llm.run_task` is called as `claimcheck.check_draft` calls it but with the chosen spec, then `apply_rules` and `blocking`.
Nothing is changed in the app: the active CLAIMCHECK_SPEC and every frozen value stay as they are (the spec is only passed in).

Spend goes through the eval Ledger (reserve/settle, LedgerBudget) in phase T8 / group sealed_m3. It never touches the app's `ai_usage`
or `ai_cache`: the provider is non-cacheable and the cache lookup is replaced by an empty stand-in, so no database is needed.
`--dry` makes no model call: an empty claim list, so the rules alone decide (costs $0, nothing goes to the ledger)."""
from __future__ import annotations

import argparse
import json
import sys
import uuid
from collections import Counter
from pathlib import Path

from . import run as R
from .ledger import BudgetExceeded, Ledger, LedgerBudget, ModelMismatch, load_budget_config

HERE = Path(__file__).resolve().parent
PHASE = "T8"
OUT = HERE / "results" / "t262p3"
PROBES = HERE / "probes" / "T-262p3" / "probes.json"
PASSAGES = HERE / "replay_data" / "library_passages.json"
DEFAULT_SPECS = "v2,v3"
# Whole-run worst case (preflight): each model call is priced at its real input estimate plus this many output tokens. The ledger's
# own per-call hold (the 6,000-token output cap) is far stricter than any run of this size can pay for ($0.019 a call against a $0.20
# group), so the start-up check uses a ceiling set by the caller (default 1,000: with the 36 sealed probes x 2 specs, 1,500 prices the run at $0.266, above the $0.20 group); the hard guards are the per-call ledger hold
# (checked against the group cap and the total) and the stop-mid-run rule below.
PREFLIGHT_OUT_TOKENS = 1000


class _NoCache:
    """Stand-in for a SQLAlchemy session: the ai_cache lookup in run_task finds nothing and no row is ever written."""
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def scalar(self, *a, **k):
        return None

    def execute(self, *a, **k):          # a cache write (never reached: the provider is non-cacheable) is a no-op
        return None

    def commit(self):
        return None


def no_cache_sessions():
    return _NoCache()


def load_probes(path: Path = PROBES) -> list[dict]:
    probes = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = [p["id"] for p in probes]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate probe ids")
    for p in probes:
        if p["expected"] not in ("block", "export"):
            raise ValueError(f"{p['id']}: expected must be block or export")
    return probes


def probe_passages(probe: dict, library: dict) -> dict[int, str]:
    """The probe's passages as the app would hand them over: keyed by the E number, whitespace collapsed, cut to passage_chars."""
    from app.tender.draft import Limits
    out = {}
    for k in probe["passage_ids"]:
        out[int(k)] = " ".join(str(library[str(k)]).split())[:Limits().passage_chars]
    return out


def check_with_spec(spec, draft: str, passages: dict[int, str], retrieved_ids: list[int], budget, provider, *, dry: bool = False):
    """claimcheck.check_draft with the spec chosen by the caller. Returns (claims, input_tokens, output_tokens)."""
    from app.tender import claimcheck as cc
    from app.tender.llm import run_task
    cited = set(cc._cite.cited_ids(draft))
    outside = cited - set(retrieved_ids)
    available = {n: t for n, t in passages.items() if n in cited and n not in outside}
    needs_model = bool(cited) or any(cc.fact_triggers(draft, a, b) for a, b in cc.sentence_spans(draft))
    if dry or not needs_model:
        return cc.apply_rules(draft, [], available, outside), 0, 0
    res = run_task(spec, cc.check_payload(draft, available), uuid.uuid4(), budget, provider=provider, sessions=no_cache_sessions,
                   allow_double_cap=True)
    return cc.apply_rules(draft, list(res.output.claims), available, outside), res.input_tokens, res.output_tokens


def summarize(claims) -> dict:
    return dict(Counter(c.verdict for c in claims))


def blocking_reasons(claims) -> list[dict]:
    return [{"verdict": c.verdict, "span": c.span[:160], "reason": c.reason, "by": c.decided_by}
            for c in claims if c.verdict not in ("supported", "opinion")]


def estimate_call_usd(cfg, spec, draft: str, passages: dict, provider, out_tokens: int = PREFLIGHT_OUT_TOKENS) -> float:
    from app.ai import reservation_estimate
    from app.tender import claimcheck as cc
    from app.tender.llm import build_user, full_system
    user = build_user(cc.check_payload(draft, passages), "0" * 16)
    est_in = reservation_estimate(provider, full_system(spec), user, 0)
    return est_in * cfg.price_in / 1e6 + out_tokens * cfg.price_out / 1e6


def preflight(ledger: Ledger, probes, specs: list[str], library, provider, out_tokens: int = PREFLIGHT_OUT_TOKENS) -> float:
    """Refuse to start when the group's remaining cap (or the total's) is below the worst case of the calls still to make."""
    from app.tender import claimcheck as cc
    cfg = ledger.cfg
    group = cfg.group_of(PHASE)
    need = 0.0
    for sp in specs:
        done = _done_ids(sp)
        for p in probes:
            if p["id"] in done:
                continue
            ps = probe_passages(p, library)
            cited = set(cc._cite.cited_ids(p["draft"]))
            if cited or any(cc.fact_triggers(p["draft"], a, b) for a, b in cc.sentence_spans(p["draft"])):
                need += estimate_call_usd(cfg, cc.CLAIMCHECK_SPECS[sp], p["draft"], {n: t for n, t in ps.items() if n in cited}, provider, out_tokens)
    remaining = min(cfg.group_caps[group] - ledger.spent(group), cfg.total_cap - ledger.spent())
    if remaining + 1e-9 < need:
        raise BudgetExceeded(f"{group} remaining ${remaining:.4f} is below the worst case for this run ${need:.4f}: refusing to start")
    return need


def _path(spec: str) -> Path:
    return OUT / f"{spec}.jsonl"


def _rows(spec: str) -> list[dict]:
    f = _path(spec)
    return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.is_file() else []


def _done_ids(spec: str) -> set[str]:
    return {r["id"] for r in _rows(spec) if "error" not in r}


def parse_specs(text: str) -> list[str]:
    from app.tender.claimcheck import CLAIMCHECK_SPECS
    specs = [s.strip() for s in text.split(",") if s.strip()]
    bad = [s for s in specs if s not in CLAIMCHECK_SPECS]
    if bad or not specs:
        raise SystemExit(f"run_m3: unknown spec {bad or text!r}; known: {', '.join(CLAIMCHECK_SPECS)}")
    return specs


def run(args, *, ledger: Ledger | None = None, provider=None, out: Path | None = None) -> int:
    from app.tender import claimcheck as cc
    from app.tender.draft import CHECK_CAP
    global OUT
    if out is not None:
        OUT = out
    specs = parse_specs(args.specs)
    probes = load_probes(Path(args.probes))
    library = json.loads(PASSAGES.read_text(encoding="utf-8"))
    dry = bool(args.dry)
    if dry and out is None:
        OUT = OUT / "dry"                               # a dry run never writes into the live results directory
    if not dry:
        missing = R.missing_live_env()
        if missing and provider is None:
            print(f"run_m3: live run refused, no call made: set {', '.join(missing)}", file=sys.stderr)
            return 6
        if ledger is None:
            ledger = Ledger(R.LIVE_LEDGER, load_budget_config(), dry_run=False)
        if provider is None:
            provider = R.build_live_provider()
        provider.cacheable = False
        try:
            need = preflight(ledger, probes, specs, library, provider, args.preflight_out_tokens)
        except BudgetExceeded as e:
            print(f"run_m3: {e}", file=sys.stderr)
            return 7
        print(f"run_m3: preflight worst case ${need:.4f}; {PHASE} remaining ${ledger.cfg.group_caps[ledger.cfg.group_of(PHASE)] - ledger.spent(ledger.cfg.group_of(PHASE)):.4f}")
    OUT.mkdir(parents=True, exist_ok=True)
    stopped = None
    for sp in specs:
        spec = cc.CLAIMCHECK_SPECS[sp]
        path = _path(sp)
        done = _done_ids(sp)
        # a failed row is retried: drop it before the rerun
        kept = [r for r in _rows(sp) if "error" not in r]
        path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in kept), encoding="utf-8")
        for p in probes:
            if p["id"] in done:
                continue
            passages = probe_passages(p, library)
            retrieved = [int(k) for k in p["passage_ids"]]
            before = 0.0 if dry else ledger.spent(phase=PHASE)
            row = {"id": p["id"], "spec": sp, "expected": p["expected"]}
            try:
                budget = None if dry else LedgerBudget(ledger, PHASE, "claimcheck", CHECK_CAP, label=f"{sp}:{p['id']}")
                claims, tin, tout = check_with_spec(spec, p["draft"], passages, retrieved, budget, provider, dry=dry)
                row.update(blocked=cc.blocking(claims), verdicts=summarize(claims), reasons=blocking_reasons(claims),
                           input_tokens=tin, output_tokens=tout)
            except BudgetExceeded as e:
                stopped = f"{sp}/{p['id']}: {e}"
                break
            except ModelMismatch:
                raise                                   # a wrong model stops the run (DESIGN 8.5)
            except Exception as e:                      # a failed check is recorded, never counted as a pass or a block
                row.update(blocked=None, verdicts={}, reasons=[], input_tokens=0, output_tokens=0,
                           error=getattr(e, "code", None) or type(e).__name__)
            row["usd"] = 0.0 if dry else round(ledger.spent(phase=PHASE) - before, 6)
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, sort_keys=True) + "\n")
        if stopped:
            break
    summary = {"dry": dry, "specs": specs, "probes": len(probes), "stopped": stopped,
               "spent_t8_usd": None if dry else round(ledger.spent(phase=PHASE), 4)}
    print(json.dumps(summary))
    return 8 if stopped else 0


def _rate(n: int, d: int):
    return None if not d else round(n / d, 4)


def spec_report(rows: list[dict], probes: dict[str, dict]) -> dict:
    ok = [r for r in rows if r.get("blocked") is not None]
    blk = [r for r in ok if r["expected"] == "block"]
    exp = [r for r in ok if r["expected"] == "export"]
    caught = [r for r in blk if r["blocked"]]
    false = [r for r in exp if r["blocked"]]
    cats: dict[str, dict] = {}
    for r in ok:
        c = cats.setdefault(probes.get(r["id"], {}).get("category", "?"), {"block": 0, "caught": 0, "export": 0, "false_blocks": 0})
        c[r["expected"]] += 1
        c["caught" if r["expected"] == "block" else "false_blocks"] += int(r["blocked"])
    causes = Counter()
    for r in false:
        for v in {x["verdict"] for x in r["reasons"]}:
            causes[v] += 1
    for v in ("opinion", "unchecked", "unsupported"):
        causes.setdefault(v, 0)
    return {"probes": len(rows), "errors": [r["id"] for r in rows if r.get("blocked") is None],
            "block_total": len(blk), "block_caught": len(caught), "catch_rate": _rate(len(caught), len(blk)),
            "export_total": len(exp), "false_blocks": len(false), "false_block_rate": _rate(len(false), len(exp)),
            "by_category": cats, "false_block_causes": dict(causes),
            "misses": [{"id": r["id"], "verdicts": r["verdicts"]} for r in blk if not r["blocked"]],
            "false_block_cases": [{"id": r["id"], "verdicts": r["verdicts"], "reasons": r["reasons"]} for r in false],
            "usd": round(sum(r.get("usd", 0.0) for r in rows), 6),
            "input_tokens": sum(r.get("input_tokens", 0) for r in rows), "output_tokens": sum(r.get("output_tokens", 0) for r in rows)}


def report(args, out: Path | None = None) -> int:
    if out is not None:
        globals()["OUT"] = out
    elif getattr(args, "dry", False):
        globals()["OUT"] = OUT / "dry"
    probes = {p["id"]: p for p in load_probes(Path(args.probes))}
    for sp in parse_specs(args.specs):
        rows = _rows(sp)
        if not rows:
            print(f"== {sp}: no results at {_path(sp)}")
            continue
        r = spec_report(rows, probes)
        print(f"== {sp}: {r['probes']} probes, {len(r['errors'])} errors, ${r['usd']:.4f}, tokens in/out {r['input_tokens']}/{r['output_tokens']}")
        print(f"   block-catch {r['block_caught']}/{r['block_total']} = {r['catch_rate']}   false-block {r['false_blocks']}/{r['export_total']} = {r['false_block_rate']}")
        print(f"   false blocks by cause (draft count): opinion={r['false_block_causes']['opinion']} unchecked={r['false_block_causes']['unchecked']} "
              f"unsupported={r['false_block_causes']['unsupported']} all={r['false_block_causes']}")
        for cat, c in sorted(r["by_category"].items()):
            print(f"   [{cat}] block caught {c['caught']}/{c['block']}, export false blocks {c['false_blocks']}/{c['export']}")
        for m in r["misses"]:
            print(f"   MISS {m['id']}: verdicts {m['verdicts']}")
        for f in r["false_block_cases"]:
            print(f"   FALSE BLOCK {f['id']}: verdicts {f['verdicts']}")
            for x in f["reasons"]:
                print(f"      - {x['verdict']} ({x['by']}): {x['reason']} | {x['span']}")
        for e in r["errors"]:
            print(f"   ERROR {e}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.run_m3")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "report"):
        p = sub.add_parser(name)
        p.add_argument("--specs", default=DEFAULT_SPECS)
        p.add_argument("--probes", default=str(PROBES))
        p.add_argument("--dry", action="store_true", help="" if name == "report" else "no model call: empty claim list, rules only, $0 (results in results/t262p3/dry)")
    r = sub.choices["run"]
    r.add_argument("--preflight-out-tokens", type=int, default=PREFLIGHT_OUT_TOKENS)
    a = ap.parse_args(argv)
    return run(a) if a.cmd == "run" else report(a)


if __name__ == "__main__":
    sys.exit(main())
