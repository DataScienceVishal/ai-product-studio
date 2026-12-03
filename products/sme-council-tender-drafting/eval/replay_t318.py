"""T-318: offline replay of eval/results/t315/v2.jsonl under the T-316 rule (stage=t316) or the T-316 rule plus the T-318 hard
predicate (stage=t318). No model, no database. Stored claims hold the pre-T-316 verdict, so every claim with reason
"No claim covered this sentence." and no cited ids is re-decided here.
    python -m eval.replay_t318 [--stage t316|t318]   (run from the product directory with PYTHONPATH=app/backend)"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

from . import run_m3 as M, score_attest as S

OLD = "No claim covered this sentence."


def replay(rows: list[dict], stage: str) -> list[dict]:
    from app.tender import claimcheck as cc
    out = copy.deepcopy(rows)
    flips = []
    for r in out:
        for c in r.get("claims") or []:
            if c.get("reason") != OLD or c.get("cited_ids") or c["verdict"] != "unchecked":
                continue
            sp = c["span"]
            if cc.fact_triggers(sp, 0, len(sp)):
                continue
            if stage == "t318" and cc.t318_hard(sp):
                continue
            c["verdict"] = "unsupported"
            flips.append((r["id"], r["expected"], sp))
    for r in out:
        r["_flips"] = [f for f in flips if f[0] == r["id"]]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="t318", choices=["t316", "t318"])
    a = ap.parse_args(argv)
    rows = M._rows("v2", Path("eval/results/t315"))
    probes = {p["id"]: p for p in M.load_probes(Path("eval/probes/T-315/probes.json"))}
    rr = replay(rows, a.stage)
    res = S.score(rr, probes)
    for r in rr:
        for f in r["_flips"]:
            print("flip", f[0], f[1], repr(f[2]))
    print(S.table(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
