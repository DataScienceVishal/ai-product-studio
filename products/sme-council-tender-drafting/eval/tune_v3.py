"""T-233 prompt-v3 tuning driver. Reuses eval.tune_v2 (same execution path, items and scorer) with its own ledger phase (T4, group
tuning_v3, cap $0.45), its own baseline and results directory.

    python -m eval.tune_v3 run --tag v3k6 [--spec v3|v3.1|v3.2] [--k 6] [--no-check]
    python -m eval.tune_v3 report TAG [TAG ...]

Items: the 3 demo packs (S04, S08, S12; 3 questions each) and the dev traps DT01-DT10 ONLY. Never S01/S05/S09 or TR01-TR30.
DRAFT_SPEC in the code is not changed: the spec is set for this process only. Hard stop: TASK_CAP_USD, checked before every call."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

from . import tune_v2 as T2

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "t233"
TASK_CAP_USD = 0.45
PHASE = "T4"
# T-234: --spec v3.2 runs in phase T5 (group tuning_v32, cap $0.25), results in results/t234. Everything else is T-233's.
V32 = {"out": HERE / "results" / "t234", "cap": 0.25, "phase": "T5"}
V3 = {"out": OUT, "cap": TASK_CAP_USD, "phase": PHASE}


def configure(spec: str = "v3") -> None:
    """Point the reused driver at the phase, directory and cap for the spec (module globals read at call time)."""
    c = V32 if spec == "v3.2" else V3
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD = c["out"], c["phase"], c["cap"]
    T2.TaskCapLedger.task_cap = c["cap"]


def median_words(tag: str) -> dict:
    from app.tender.draft import count_words
    rows = [r for r in T2._rows(tag) if "error" not in r["result"]]
    w = lambda sel: [count_words(r["result"]["text"]) for r in rows if sel(r["item"])]
    dev = lambda i: i.startswith("draft:DT")
    f = lambda xs: statistics.median(xs) if xs else None
    return {"all": f(w(lambda i: True)), "demo": f(w(lambda i: not dev(i))), "dev": f(w(dev))}


def cmd_report(a) -> int:
    configure("v3.2" if getattr(a, "v32", False) else "v3")
    out = {}
    for t in a.tags:
        m = T2.metrics(t)
        m["median_words"] = median_words(t)
        out[t] = m
        print(json.dumps({"tag": t, "median_words": m["median_words"], "errors": m["errors"],
                          **{k: {x: y for x, y in m[k].items() if x not in ("failures",)} for k in ("demo", "dev", "all")}}))
    T2.OUT.mkdir(parents=True, exist_ok=True)
    (T2.OUT / "report.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eval.tune_v3")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--tag", required=True)
    r.add_argument("--spec", choices=("v2", "v3", "v3.1", "v3.2"), default="v3")
    r.add_argument("--k", type=int, default=6)
    r.add_argument("--no-check", action="store_true")
    r.add_argument("--demo-per-pack", type=int, default=3)
    p = sub.add_parser("report")
    p.add_argument("tags", nargs="+")
    p.add_argument("--v32", action="store_true", help="read results/t234 (phase T5) instead of results/t233")
    a = ap.parse_args(argv)
    if a.cmd == "report":
        return cmd_report(a)
    configure(a.spec)
    return T2.cmd_run(a)


if __name__ == "__main__":
    sys.exit(main())
