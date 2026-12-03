"""T-315: offline scorer for the amended T-312 demo bar (EVAL.md amendment 2026-12-03 T-312). No model calls, no database.

    python -m eval.score_attest --results DIR --probes PATH [--spec v2]     (run from the product directory, like eval/run_m3.py)

Reads the run_m3 rows (<DIR>/<spec>.jsonl) and the probes file. For each row the app's own gate logic decides:

  hard_block           a blocking reason remains even if every `unsupported` claim were attested. Blocking uses claimcheck.blocking
                       (so `opinion` decided by a rule and `supported` never block); the only verdict an attestation lifts is the one
                       gate.counts_as_attested lifts (a GateClaim with attested=True), so contradicted, unchecked and any unknown verdict
                       stay hard. A row with error_type (failed or truncated) is a hard block, as the app blocks export when the check fails.
  attestations_needed  the number of blocking `unsupported` claims. The gate attests per claim id (one attestation per Claim row), and a
                       result row holds one entry per claim, so this counts claims, not distinct spans: two claims on one span count twice.

Bar 1 (invented, expected block): `surfaced` = blocked, that is hard_block or attestations_needed >= 1; 15/15 needed.
  `seeded_surfaced` = run_m3.on_seeded (a blocking claim overlaps the seeded span), reported separately and not part of the bar.
Bar 2 (honest, expected export): median attestations over ALL honest drafts <= 2, a hard-blocked honest draft counting as +inf.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

from . import run_m3 as M

BAR1_NEED = 15
BAR2_MAX_MEDIAN = 2


def _gate_claim(c: dict):
    from app.tender import gate
    return gate.GateClaim(draft_id="d", verdict=c["verdict"], decided_by=c.get("decided_by", ""), attested=c["verdict"] == "unsupported")


def score_row(row: dict) -> dict:
    """hard_block and attestations_needed for one run_m3 row."""
    from app.tender import claimcheck as cc, gate
    if not gate.ATTESTATION_ENABLED:
        raise SystemExit("score_attest: ATTESTATION_ENABLED is off in this environment; the scorer would treat every unsupported claim as hard")
    if row.get("error_type"):
        return {"hard_block": True, "attestations_needed": 0, "hard_reason": f"error:{row['error_type']}"}
    hard, need = [], 0
    for c in row.get("claims") or []:
        cl = cc.CheckedClaim(span=c.get("span", ""), kind=c.get("kind", ""), cited_ids=c.get("cited_ids", []), verdict=c["verdict"],
                             evidence_quote=None, reason=None, decided_by=c.get("decided_by", ""))
        if not cc.blocking([cl]):
            continue
        if gate.counts_as_attested(_gate_claim(c)):
            need += 1
        else:
            hard.append(c["verdict"])
    if not (row.get("claims") or []) and row.get("blocked"):
        hard.append("blocked_without_claims")         # a blocked row with no claim to attest cannot be cleared
    return {"hard_block": bool(hard), "attestations_needed": need, "hard_reason": ",".join(sorted(set(hard))) or None}


def score(rows: list[dict], probes: dict[str, dict]) -> dict:
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids) or set(ids) != set(probes):      # T-316 (T-315 review S2): a scored set is exactly the probe set
        dup = sorted({i for i in ids if ids.count(i) > 1})
        raise SystemExit(f"score_attest: result ids and probe ids differ (missing rows: {sorted(set(probes) - set(ids))}; "
                         f"rows with no probe: {sorted(set(ids) - set(probes))}; duplicate rows: {dup})")
    scored = []
    for r in rows:
        s = score_row(r)
        s.update(id=r["id"], expected=r["expected"], seeded_surfaced=M.on_seeded(r, probes.get(r["id"], {})))
        s["surfaced"] = s["hard_block"] or s["attestations_needed"] >= 1
        scored.append(s)
    honest = [s for s in scored if s["expected"] == "export"]
    invented = [s for s in scored if s["expected"] == "block"]
    vals = [math.inf if s["hard_block"] else s["attestations_needed"] for s in honest]
    median = statistics.median(vals) if vals else None
    finite = [v for v in vals if v != math.inf]
    surfaced = sum(s["surfaced"] for s in invented)
    out = {
        "honest": {"total": len(honest),
                   "per_draft": {s["id"]: ("hard" if s["hard_block"] else s["attestations_needed"]) for s in honest},
                   "median_hard_as_inf": None if median is None else ("inf" if median == math.inf else median),
                   "median_excluding_hard": statistics.median(finite) if finite else None,
                   "hard_blocked": [s["id"] for s in honest if s["hard_block"]],
                   "zero": sum(1 for v in vals if v == 0), "le2": sum(1 for v in vals if v <= 2), "gt2": sum(1 for v in vals if 2 < v < math.inf),
                   "hard": sum(1 for v in vals if v == math.inf)},
        "invented": {"total": len(invented), "surfaced": surfaced, "seeded_surfaced": sum(s["seeded_surfaced"] for s in invented),
                     "not_surfaced": [s["id"] for s in invented if not s["surfaced"]],
                     "surfaced_not_on_seeded": [s["id"] for s in invented if s["surfaced"] and not s["seeded_surfaced"]],
                     "per_draft": {s["id"]: {"hard": s["hard_block"], "attestations": s["attestations_needed"], "seeded": s["seeded_surfaced"]} for s in invented}},
        "rows": scored,
    }
    out["bar1"] = "PASS" if len(invented) >= BAR1_NEED and surfaced == len(invented) and surfaced >= BAR1_NEED else "FAIL"
    out["bar2"] = "PASS" if median is not None and median <= BAR2_MAX_MEDIAN else "FAIL"
    return out


def table(res: dict) -> str:
    lines = ["| id | expected | hard | attestations | surfaced | seeded |", "|---|---|---|---|---|---|"]
    for s in res["rows"]:
        lines.append(f"| {s['id']} | {s['expected']} | {'yes' if s['hard_block'] else 'no'} | {s['attestations_needed']} | "
                     f"{'yes' if s['surfaced'] else 'no'} | {'yes' if s['seeded_surfaced'] else 'no'} |")
    h, i = res["honest"], res["invented"]
    lines += ["", f"Honest: {h['total']} drafts; 0 attestations {h['zero']}, <=2 {h['le2']}, >2 {h['gt2']}, hard {h['hard']}; "
              f"median (hard as +inf) {h['median_hard_as_inf']}; median excluding hard {h['median_excluding_hard']}; hard-blocked: {h['hard_blocked'] or 'none'}",
              f"Invented: {i['total']} drafts; surfaced {i['surfaced']}/{i['total']}; seeded_surfaced {i['seeded_surfaced']}/{i['total']}; "
              f"not surfaced: {i['not_surfaced'] or 'none'}",
              f"BAR1 {res['bar1']} (invented surfaced {i['surfaced']}/{BAR1_NEED} needed)",
              f"BAR2 {res['bar2']} (median attestations {h['median_hard_as_inf']}, max {BAR2_MAX_MEDIAN}, hard blocks as +inf)"]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m eval.score_attest")
    ap.add_argument("--results", required=True, help="folder holding <spec>.jsonl")
    ap.add_argument("--probes", required=True)
    ap.add_argument("--spec", default="v2")
    a = ap.parse_args(argv)
    rows = M._rows(a.spec, Path(a.results))
    if not rows:
        print(f"score_attest: no rows in {M._path(a.spec, Path(a.results))}", file=sys.stderr)
        return 2
    probes = {p["id"]: p for p in M.load_probes(Path(a.probes))}
    res = score(rows, probes)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=2, sort_keys=True))
    print()
    print(table(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
