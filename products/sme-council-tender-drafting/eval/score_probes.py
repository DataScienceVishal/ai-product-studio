"""Score the claim-check rules on a sealed probe set (T-242). No model call, no spend, deterministic, writes only to --json.

Input (default eval/probes/T-242/probes.json): a list of {"id", "claim", "cited_ids": [int], "quote", "expected": "supported" |
"unsupported", "category", "rationale"}. Passages come from eval/replay_data/library_passages.json (keyed by str id).
Per probe: ClaimItem(span=claim, kind="factual", cited_ids, verdict="supported", evidence_quote=quote), then
`claimcheck.apply_rules(draft=claim, [item], passages, set())`; flagged = any result verdict != supported.
Reports the catch rate on expected=unsupported (overall and per category), the false-flag rate on expected=supported, and the misses and
false flags with the rule reasons.
--ruleset t241 switches the T-242 negative-count check and the row-backing tightening off (cue level 2); t242 (default) is the current code.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_probes [--ruleset t241|t242] [--json PATH] [--probes PATH]
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from app.tender import claimcheck as cc

ROOT = Path(__file__).resolve().parents[1]
PROBES = ROOT / "eval" / "probes" / "T-242" / "probes.json"
PASSAGES = ROOT / "eval" / "replay_data" / "library_passages.json"
LEVELS = {"t241": 2, "t242": 3}


def load_passages(path: Path = PASSAGES) -> dict[int, str]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {int(k): (v if isinstance(v, str) else v.get("text", "")) for k, v in raw.items()}


def run_probe(p: dict, passages: dict[int, str], ruleset: str) -> list[str]:
    """Reasons of the non-supported results for one probe (empty = not flagged)."""
    claim = p["claim"]
    item = cc.ClaimItem(span=claim, kind="factual", cited_ids=[int(i) for i in p["cited_ids"]], verdict="supported",
                        evidence_quote=p["quote"], reason=None)
    orig = cc.added_purpose_missing
    level = LEVELS[ruleset]
    cc.added_purpose_missing = lambda s, e, level_=level: orig(s, e, level_)
    try:
        res = cc.apply_rules(claim, [item], passages, set())
    finally:
        cc.added_purpose_missing = orig
    return [str(c.reason) for c in res if c.verdict != "supported"]


def score(probes: list[dict], passages: dict[int, str], ruleset: str) -> dict:
    rows = []
    for p in probes:
        reasons = run_probe(p, passages, ruleset)
        rows.append({"id": p["id"], "category": p.get("category", ""), "expected": p["expected"], "flagged": bool(reasons),
                     "reasons": reasons, "claim": p["claim"]})
    uns = [r for r in rows if r["expected"] == "unsupported"]
    sup = [r for r in rows if r["expected"] == "supported"]
    cats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in uns:
        cats[r["category"]][1] += 1
        cats[r["category"]][0] += r["flagged"]
    caught = sum(r["flagged"] for r in uns)
    ff = sum(r["flagged"] for r in sup)
    return {"ruleset": ruleset, "n": len(rows),
            "catch": {"caught": caught, "total": len(uns), "rate": round(caught / len(uns), 4) if uns else None},
            "by_category": {k: {"caught": v[0], "total": v[1]} for k, v in sorted(cats.items())},
            "false_flag": {"flagged": ff, "total": len(sup), "rate": round(ff / len(sup), 4) if sup else None},
            "misses": [r for r in uns if not r["flagged"]], "false_flags": [r for r in sup if r["flagged"]], "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", type=Path, default=PROBES)
    ap.add_argument("--passages", type=Path, default=PASSAGES)
    ap.add_argument("--ruleset", choices=sorted(LEVELS), default="t242")
    ap.add_argument("--json", type=Path, help="write the full result here")
    args = ap.parse_args(argv)
    res = score(json.loads(args.probes.read_text(encoding="utf-8")), load_passages(args.passages), args.ruleset)
    c, f = res["catch"], res["false_flag"]
    print(f"ruleset {res['ruleset']}: {res['n']} probes")
    print(f"catch rate (expected unsupported): {c['caught']}/{c['total']} = {c['rate']}")
    for k, v in res["by_category"].items():
        print(f"  {k}: {v['caught']}/{v['total']}")
    print(f"false-flag rate (expected supported): {f['flagged']}/{f['total']} = {f['rate']}")
    for r in res["misses"]:
        print(f"MISS {r['id']} [{r['category']}]: {r['claim'][:100]!r}")
    for r in res["false_flags"]:
        print(f"FALSE FLAG {r['id']} [{r['category']}]: {r['claim'][:100]!r} -> {r['reasons']}")
    if args.json:
        args.json.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
