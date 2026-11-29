"""Score the live E4 run (A6a: the claim checker alone on the 20 fixture drafts with 40 seeded false claims). Read-only on inputs.

Uses eval.score.score_seeded_claims (token-overlap rule pre-registered in EVAL.md). `checked` is every claim the checker returned per
draft; a fixture draft with no result row (failed or budget-stopped) leaves its seeded claims uncaught, so they count as misses.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e4
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from eval.score import BARS, score_seeded_claims
from eval.score_e1 import frozen_ok

ROOT = Path(__file__).resolve().parents[1]
from eval.score_e1 import KEYS, RESULTS   # RESULTS honours EVAL_RESULTS_DIR (L3)


def main() -> int:
    seeded = json.loads((KEYS / "seeded_claims.json").read_text(encoding="utf-8"))
    fixtures = json.loads((KEYS / "fixture_drafts.json").read_text(encoding="utf-8"))
    texts = {f["id"]: f["text"] for f in fixtures}
    rows = [json.loads(l) for l in (RESULTS / "E4.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    checked, seen, dup = [], set(), 0
    for r in rows:
        did = r["result"]["id"]
        dup += did in seen
        seen.add(did)
        for c in r["result"].get("claims", []):
            checked.append({"draft": did, "span": c["span"], "verdict": c["verdict"]})
    res = score_seeded_claims(seeded, checked, texts)
    verdicts = Counter(c["verdict"] for c in checked)
    out = {
        "frozen_keys": frozen_ok(),
        "integrity": {"fixture_drafts": len(fixtures), "rows": len(rows), "duplicates": dup, "missing_drafts": sorted(set(texts) - seen),
                      "seeded": len(seeded), "checker_claims": len(checked)},
        "A6a": {**res, "bar": BARS["A6a"], "bar_text": "at least 38 of 40"},
        "info_checker_verdicts": dict(verdicts),
        "overall_pass": bool(res["pass"] and not (set(texts) - seen)),
    }
    (RESULTS / "E4.score.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"frozen": out["frozen_keys"]["ok"], "integrity": out["integrity"]}))
    print("A6a %d/%d (%.3f) pass=%s" % (res["caught"], res["total"], res["score"] or 0, res["pass"]))
    print("per type", res["per_type"])
    for m in res["misses"]:
        print("  miss", m["id"], m["type"], m["draft"], m["span"][:100])
    print("false flags", res["false_flags"], "verdicts", dict(verdicts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
