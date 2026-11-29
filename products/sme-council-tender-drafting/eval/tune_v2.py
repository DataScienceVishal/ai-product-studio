"""T-229 prompt-v2 tuning driver (tuning data only: the 3 demo packs and the 10-question dev trap set; never held-out packs or TR01-TR30).

    python -m eval.tune_v2 run --tag v2k6 --spec v2 --k 6 [--no-check] [--demo-per-pack 3]
    python -m eval.tune_v2 report TAG [TAG ...]

`run` goes through the harness's own execution path (eval.run._run_plan: ledger holds, LedgerBudget, tuning-phase cache bypass) under
the ledger phase label T3 (tuning group). It adds one thing the harness does not have: a cap for THIS task (TASK_CAP_USD), checked
by the ledger before every call against the spend since the first call of the task (eval/results/t229/start.json). It never changes
the active prompt, APP_PASSAGES or any frozen file: the spec and k are set on the module for this process only. Results go to
eval/results/t229/<tag>/. `report` scores them offline with the unchanged eval/score.py (A4 style share of uncited sentences)."""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from . import run as R
from .ledger import BudgetExceeded, Ledger, load_budget_config

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "t229"
TASK_CAP_USD = 0.45
PHASE = "T3"                    # ledger phase label: the tuning group, so the $2.00 tuning sub-cap also holds
DEV_TRAP_FILE = "dev_trap_set.json"
PROBE_FILE: Path | None = None   # T-236: dev-only partial-figure probes (eval/tune_probes.json); set per process by eval.tune_v3


class TaskCapLedger(Ledger):
    """Refuses a hold when spend since the task's baseline plus this hold's worst case would pass TASK_CAP_USD."""
    baseline = 0.0
    task_cap = TASK_CAP_USD

    def reserve(self, phase, task, label, worst):
        used = self.spent() - self.baseline
        if used + worst > self.task_cap + 1e-9:
            raise BudgetExceeded(f"T-229 task cap ${self.task_cap:.2f}: ${used:.4f} used + worst case ${worst:.4f}; call refused")
        return super().reserve(phase, task, label, worst)


def _baseline(ledger: Ledger) -> float:
    OUT.mkdir(parents=True, exist_ok=True)
    f = OUT / "start.json"
    if f.is_file():
        return float(json.loads(f.read_text())["ledger_spent_usd"])
    v = round(ledger.spent(), 6)
    f.write_text(json.dumps({"ledger_spent_usd": v, "task_cap_usd": TASK_CAP_USD}, indent=2) + "\n")
    return v


def plan(ctx: R.Context, demo_per_pack: int) -> list[R.Item]:
    demo, _held = R.pack_names(ctx)
    qs = [q for n in demo[:R.DEMO_PACKS] for q in R.demo_questions(ctx, n, demo_per_pack)]
    qs += R._json(ctx, DEV_TRAP_FILE, "the 10-question dev trap set")
    if PROBE_FILE is not None:
        qs += json.loads(PROBE_FILE.read_text(encoding="utf-8"))
    return R._draft_items(qs)


def override_passages(dr, k: int) -> None:
    """Make the drafter show k passages. `Limits()` captures its default at import, so the class is rebuilt as a real
    dataclass (a bare subclass keeps the parent's generated __init__ and silently stays at 6: the T-229 "k=8" bug)."""
    dr.APP_PASSAGES = k
    base = dr.Limits

    @dataclasses.dataclass
    class Limits(base):
        passages: int = k
    dr.Limits = Limits


def check_passage_counts(rows: list[dict], k: int) -> None:
    """Every drafted row must have shown exactly k passages, or the run is not the configuration it claims to be."""
    bad = {r["item"]: len(r["result"].get("retrieved_ids", [])) for r in rows
           if "error" not in r["result"] and len(r["result"].get("retrieved_ids", [])) != k}
    if bad:
        raise AssertionError(f"tune_v2: passage count != k={k} on {len(bad)} rows: {bad}")


def cmd_run(a) -> int:
    from sqlalchemy import select
    from app.config import Settings
    from app.db import Database
    from app.models import Tenant
    from app.tender import draft as dr
    from .seed import FIRM
    missing = R.missing_live_env()
    if missing:
        print(f"tune_v2: live run refused, no call made: set {', '.join(missing)}", file=sys.stderr)
        return 6
    db = Database(Settings().database_url)
    if not R.local_database(Settings().database_url):
        print("tune_v2: DATABASE_URL is not local; refusing", file=sys.stderr)
        return 5
    with db.sessions() as s:
        tenant_id = s.scalar(select(Tenant.id).where(Tenant.name == FIRM))
    if tenant_id is None:
        print("tune_v2: demo tenant not found; run `python -m eval.seed` first", file=sys.stderr)
        return 4
    # process-local configuration only
    dr.DRAFT_SPEC = dr.DRAFT_SPECS[a.spec]
    override_passages(dr, a.k)
    ledger = TaskCapLedger(R.LIVE_LEDGER, load_budget_config(), dry_run=False)
    TaskCapLedger.baseline = _baseline(ledger)
    provider = R.build_live_provider()
    ctx = R.Context(provider, ledger, db.sessions, tenant_id, retrieve=R.retriever(db.sessions, tenant_id),
                    load_pack=R.pack_loader(R.PRODUCT / "demo-data" / "packs"), results_dir=OUT / a.tag, dry=False)
    if a.no_check:
        ctx.claimcheck = lambda budget, text, hits, **kw: []
    items = plan(ctx, a.demo_per_pack)
    path = ctx.results_dir / f"{PHASE}.jsonl"
    ctx.results_dir.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)
    done = {json.loads(l)["item"] for l in path.read_text().splitlines() if l.strip()}
    provider.cacheable = False
    res = R._run_plan(PHASE, ctx, items, path, done, True, True)
    check_passage_counts(_rows(a.tag), a.k)
    res.update(tag=a.tag, spec=a.spec, k=a.k, spent_this_task_usd=round(ledger.spent() - ledger.baseline, 4))
    (ctx.results_dir / "run_summary.json").write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))
    return 8 if res.get("stopped") else 0


def _rows(tag: str) -> list[dict]:
    f = OUT / tag / f"{PHASE}.jsonl"
    return [json.loads(l) for l in f.read_text().splitlines() if l.strip()]


def metrics(tag: str) -> dict:
    from app.tender.draft import _GAP
    from .score import score_traceability
    rows = _rows(tag)
    ok = [r for r in rows if "error" not in r["result"]]
    drafts = [{"id": r["item"], "text": r["result"]["text"], "retrieved_ids": r["result"]["retrieved_ids"],
               "live_ids": r["result"]["retrieved_ids"], "word_limit": r["result"].get("word_limit")} for r in ok]
    def part(sel):
        ds = [d for d in drafts if sel(d["id"])]
        a4 = score_traceability(ds)
        claims = [c for r in ok if sel(r["item"]) for c in r["result"].get("claims", [])]
        flagged = [c for c in claims if c.get("verdict") in ("unsupported", "contradicted")]
        over = [d["id"] for d in ds if d["word_limit"] and __import__("app.tender.draft", fromlist=["x"]).count_words(d["text"]) > d["word_limit"]]
        return {"drafts": len(ds), "a4_claims": a4["claims"], "a4_uncited": a4["claims"] - a4["resolved"],
                "uncited_share": None if not a4["claims"] else round(1 - a4["resolved"] / a4["claims"], 4),
                "with_marker": sum(1 for d in ds if _GAP.search(d["text"])),
                "multi_id_brackets": sum(len(__import__("re").findall(r"\[E-\d+\s*[,;]", d["text"])) for d in ds),
                "checker_claims": len(claims), "flagged": len(flagged),
                "flag_rate": None if not claims else round(len(flagged) / len(claims), 4), "over_limit": over,
                "failures": [f for f in a4["failures"]]}
    dev = lambda i: i.startswith("draft:DT")
    return {"tag": tag, "rows": len(rows), "errors": len(rows) - len(ok), "demo": part(lambda i: not dev(i)), "dev": part(dev),
            "all": part(lambda i: True), "items": sorted(r["item"] for r in rows)}


def cmd_report(a) -> int:
    out = {t: metrics(t) for t in a.tags}
    for t, m in out.items():
        print(json.dumps({k: {x: y for x, y in v.items() if x != "failures"} if isinstance(v, dict) else v for k, v in m.items() if k != "items"}))
    (OUT / "report.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.tune_v2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--tag", required=True)
    r.add_argument("--spec", choices=("v1", "v2"), required=True)
    r.add_argument("--k", type=int, required=True)
    r.add_argument("--no-check", action="store_true", help="draft only (no claim check): cheaper, no flag rate")
    r.add_argument("--demo-per-pack", type=int, default=3)
    p = sub.add_parser("report")
    p.add_argument("tags", nargs="+")
    a = ap.parse_args(argv)
    return cmd_run(a) if a.cmd == "run" else cmd_report(a)


if __name__ == "__main__":
    sys.exit(main())
