"""T-233 prompt-v3 tuning driver. Reuses eval.tune_v2 (same execution path, items and scorer) with its own ledger phase (T4, group
tuning_v3, cap $0.45), its own baseline and results directory.

    python -m eval.tune_v3 run --tag v3k6 [--spec v2|v3|v3.1|v3.2|v3.3|v3.4|v3.5] [--phase-config v3.5] [--k 6] [--no-check]
    python -m eval.tune_v3 report [--spec v3|v3.1|v3.2|v3.3|v3.4|v3.5] TAG [TAG ...]     (--v32 is the old alias of --spec v3.2)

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
# T-236: --spec v3.3 runs in the SAME phase and group as v3.2 (T5, group tuning_v32, cap $0.25 for the whole group), results in
# results/t236, with the DP probes added. Its baseline is the T-234 start (copied into t236/start.json), so the $0.25 task cap
# counts the T-234 spend too, and the ledger's own group cap is never exceeded.
V33 = {"out": HERE / "results" / "t236", "cap": 0.25, "phase": "T5", "baseline_from": V32["out"], "probes": HERE / "tune_probes.json"}
# T-237: --spec v3.4 runs in phase T6 (group tuning_v34, cap $0.15), results in results/t237 (a fresh directory, so the withdrawn
# t236 probe rows can never mix in), probes DP05-DP08. Its baseline is the ledger total at the start of the run, so the $0.15 task
# cap counts only T6 spend.
V34 = {"out": HERE / "results" / "t237", "cap": 0.15, "phase": "T6", "probes": HERE / "tune_probes.json"}
# T-238: --spec v3.5 runs in phase T7 (group tuning_v35, cap $0.40), results in results/t238. The same directory and baseline serve the
# whole task (v3.5, v3.5 rep 2 and the v2 repeat): the baseline is the ledger total when the FIRST t238 run starts (start.json is
# written once and reused by every later run), so the $0.40 task cap counts all T7 spend across the three runs. The v2 repeat is
# `--spec v2 --phase-config v3.5` (the prompt is v2; only the phase, directory, cap and probes come from the v3.5 config).
V35 = {"out": HERE / "results" / "t238", "cap": 0.40, "phase": "T7", "probes": HERE / "tune_probes.json"}
CONFIGS = {"v3": V3, "v3.1": V3, "v3.2": V32, "v3.3": V33, "v3.4": V34, "v3.5": V35}   # --spec v2 keeps T-233's T4 settings (tuning_v3 is nearly spent: the ledger refuses)


def configure(spec: str = "v3") -> None:
    """Point the reused driver at the phase, directory and cap for the spec (module globals read at call time)."""
    c = CONFIGS.get(spec, V3)
    T2.OUT, T2.PHASE, T2.TASK_CAP_USD = c["out"], c["phase"], c["cap"]
    T2.TaskCapLedger.task_cap = c["cap"]
    T2.PROBE_FILE = c.get("probes")
    if "baseline_from" in c and not (c["out"] / "start.json").is_file():
        c["out"].mkdir(parents=True, exist_ok=True)
        (c["out"] / "start.json").write_text((c["baseline_from"] / "start.json").read_text())


def is_probe(item: str) -> bool:
    """Items kept out of the common-item numbers: the DP probes (new in v3.3) and DT10 (v3.1 never ran it), so every
    report is the like-for-like 18-item view. They are listed separately by probe_rows."""
    return item.startswith("draft:DP") or item.startswith("draft:DT10")


def common_metrics(tag: str) -> dict:
    """T2.metrics over the rows without the DP probes, so the numbers compare with runs that never had them."""
    orig = T2._rows
    T2._rows = lambda t: [r for r in orig(t) if not is_probe(r["item"])]
    try:
        return T2.metrics(tag)
    finally:
        T2._rows = orig


def probe_rows(tag: str) -> list[dict]:
    from app.tender.draft import _GAP
    return [{"item": r["item"], "has_marker": bool(_GAP.search(r["result"].get("text", ""))), "text": r["result"].get("text", "")}
            for r in T2._rows(tag) if "error" not in r["result"] and is_probe(r["item"])]


def median_words(tag: str) -> dict:
    from app.tender.draft import count_words
    rows = [r for r in T2._rows(tag) if "error" not in r["result"] and not is_probe(r["item"])]
    w = lambda sel: [count_words(r["result"]["text"]) for r in rows if sel(r["item"])]
    dev = lambda i: i.startswith("draft:DT")
    f = lambda xs: statistics.median(xs) if xs else None
    return {"all": f(w(lambda i: True)), "demo": f(w(lambda i: not dev(i))), "dev": f(w(dev))}


def cmd_report(a) -> int:
    configure("v3.2" if getattr(a, "v32", False) else getattr(a, "spec", "v3"))
    out = {}
    for t in a.tags:
        m = common_metrics(t)
        m["probes"] = probe_rows(t)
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
    r.add_argument("--spec", choices=("v2", "v3", "v3.1", "v3.2", "v3.3", "v3.4", "v3.5"), default="v3")
    r.add_argument("--phase-config", choices=tuple(CONFIGS), default=None,
                   help="phase, results dir, cap and probes of this spec's config, for a different prompt (v2 repeat: --spec v2 --phase-config v3.5)")
    r.add_argument("--k", type=int, default=6)
    r.add_argument("--no-check", action="store_true")
    r.add_argument("--demo-per-pack", type=int, default=3)
    p = sub.add_parser("report")
    p.add_argument("tags", nargs="+")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--spec", choices=("v3", "v3.1", "v3.2", "v3.3", "v3.4", "v3.5"), default="v3",
                   help="which results directory to read (v3 and v3.1: t233, v3.2: t234, v3.3: t236, v3.4: t237, v3.5 and the T7 v2 repeat: t238)")
    g.add_argument("--v32", action="store_true", help="alias of --spec v3.2 (kept for old command lines; not with --spec)")
    a = ap.parse_args(argv)
    if a.cmd == "report":
        return cmd_report(a)
    configure(a.phase_config or a.spec)
    return T2.cmd_run(a)


if __name__ == "__main__":
    sys.exit(main())
