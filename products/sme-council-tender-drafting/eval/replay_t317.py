"""T-317: offline claim-level replay of eval/results/t315/v2.jsonl through the CURRENT claimcheck.apply_rules (no model, no db).
Every stored claim that the model judged supported (model_verdict) is re-run alone (span as the draft, the model's quote, the
library text of its cited passages) and compared to the stored post-rule verdict. Run from the product folder:
    PYTHONPATH=app/backend python -m eval.replay_t317 [--out PATH]
Prints, per probe row, the claims whose rule outcome differs from the stored one, and the totals by expected label."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def replay() -> dict:
    from app.tender import claimcheck as cc
    pas = {int(k): v for k, v in json.loads((ROOT / "eval/replay_data/library_passages.json").read_text()).items()}
    rows = [json.loads(l) for l in (ROOT / "eval/results/t315/v2.jsonl").read_text().splitlines() if l.strip()]
    res = {"changed": [], "blocked_by_rule": {"export": 0, "block": 0}, "rule_claims": 0}
    for r in rows:
        for c in r["claims"]:
            if c.get("model_verdict") != "supported" or not c.get("cited_ids") or "[E-" not in c["span"]:   # cited-in-span claims only (a span cut off from its citation is an artefact)
                continue
            item = cc.ClaimItem(span=c["span"], kind=c["kind"], cited_ids=c["cited_ids"], verdict="supported",
                                evidence_quote=c.get("model_quote"), reason=None)
            ps = {i: pas[i] for i in c["cited_ids"] if i in pas}
            out = cc.apply_rules(c["span"], [item], ps, set())
            now = next((o for o in out if o.span == c["span"]), out[0])
            was = c["verdict"]
            if now.verdict != was:
                res["changed"].append({"id": r["id"], "expected": r["expected"], "span": c["span"], "stored": was, "now": now.verdict,
                                       "reason": now.reason})
            res["rule_claims"] += 1
            if now.verdict != "supported":
                res["blocked_by_rule"][r["expected"]] += 1
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    out = replay()
    print(json.dumps(out, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1))
