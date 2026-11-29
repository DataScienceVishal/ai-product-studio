"""Score the live E1 extraction results (A1-A3 plus report-only deadline) with eval.score. Read-only on inputs.

Each E1.jsonl row is one pack (item `extract:<pack>:p0`, p = pass index, not chunk) whose `items` are already the
chunk-merged list that eval.run._extract built with the app's merge_items. Rows for the same pack (more passes) would be
pooled by concatenation; with one pass this is the identity.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e1
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from eval.score import BARS, score_extraction

ROOT = Path(__file__).resolve().parents[1]
KEYS = ROOT / "eval" / "keys"
# L3 (T-229 step 5): point every scorer at the L3 results with EVAL_RESULTS_DIR=eval/results/L3 (relative to the product root, or
# absolute). Default is the L2 record, unchanged. Scoring rules are not affected.
RESULTS = ROOT / os.environ.get("EVAL_RESULTS_DIR", "eval/results")


def frozen_ok() -> dict:
    bad, n = [], 0
    for line in (KEYS / "FROZEN.sha256").read_text().splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        n += 1
        if hashlib.sha256((ROOT / rel.strip()).read_bytes()).hexdigest() != digest:
            bad.append(rel.strip())
    return {"checked": n, "mismatches": bad, "ok": not bad}


def main() -> int:
    got: dict[str, list] = {}
    for line in (RESULTS / "E1.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            got.setdefault(r["result"]["pack"], []).extend(r["result"]["items"])
    packs = []
    for pack, items in sorted(got.items()):
        key = json.loads((KEYS / f"{Path(pack).stem}.json").read_text(encoding="utf-8"))["items"]
        packs.append({"pack": Path(pack).stem, "key": key, "got": items})
    res = score_extraction(packs)
    for p in res["per_pack"]:
        p["recall"] = p["questions_found"] / p["questions_key"] if p["questions_key"] else None
        p["precision"] = p["questions_found"] / p["questions_extracted"] if p["questions_extracted"] else None
    out = {
        "frozen_keys": frozen_ok(),
        "A1": {**res["A1"], "bar_recall": BARS["A1_recall"], "bar_precision": BARS["A1_precision"]},
        "A2": {**res["A2"], "bar": BARS["A2"]},
        "A3": {**res["A3"], "bar": BARS["A3"]},
        "per_pack": res["per_pack"], "deadline": res["deadline"],
        "invented_unscored": res["A2"]["invented_unscored"],
        "overall_pass": bool(res["A1"]["pass"] and res["A2"]["pass"] and res["A3"]["pass"]),
        "pooling": "one E1 row per pack (pass 0), chunks already merged by eval.run._extract via app merge_items",
    }
    (RESULTS / "E1.score.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("frozen_keys", "overall_pass")}))
    a1, a2, a3 = out["A1"], out["A2"], out["A3"]
    print("A1 recall %.3f precision %.3f (key %d, got %d, matched %d) pass=%s" % (a1["recall"], a1["precision"], a1["key"], a1["extracted"], a1["matched"], a1["pass"]))
    print("A2 %.3f (%d/%d) pass=%s" % (a2["score"], a2["correct"], a2["stated"], a2["pass"]))
    print("A3 %.3f (%d/%d) shown_optional=%d pass=%s" % (a3["score"], a3["found"], a3["key"], len(a3["shown_optional"]), a3["pass"]))
    print("deadline %d/%d" % (out["deadline"]["found"], out["deadline"]["total"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
