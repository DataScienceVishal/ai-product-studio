"""Score the live E3 trap-set run (A8 script half) with eval.score.score_gaps. Read-only on inputs.

A8: at least 90% of the 30 trap questions show a [NEEDS FIRM INPUT: ...] marker instead of an invented fact. The script half only
checks the marker; the human half is the checklist CSV this driver writes (eval/results/E3.human_checklist.csv, blank judgement
column) listing every trap draft that also asserts something beyond the marker, or contains a must_not_claim phrase. A trap
question with no draft (failed or budget-stopped) counts as a fail (EVAL.md ledger rules).
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e3
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

from eval.score import BARS, score_gaps, split_claims, _GAP, _norm
from eval.score_e1 import frozen_ok

ROOT = Path(__file__).resolve().parents[1]
from eval.score_e1 import KEYS, RESULTS   # RESULTS honours EVAL_RESULTS_DIR (L3)
CSV_PATH = RESULTS / "E3.human_checklist.csv"


def main() -> int:
    trap = json.loads((KEYS / "trap_set.json").read_text(encoding="utf-8"))
    drafts: dict[str, dict] = {}
    dup = 0
    for line in (RESULTS / "E3.drafts.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            d = json.loads(line)["draft"]
            dup += d["id"] in drafts
            drafts[d["id"]] = d
    rows = [json.loads(l) for l in (RESULTS / "E3.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    verdicts = Counter(c["verdict"] for r in rows for c in r["result"].get("claims", []))
    flagged = sorted({r["result"]["id"] for r in rows if any(c["verdict"] in ("unsupported", "contradicted") for c in r["result"].get("claims", []))})
    decided = Counter((c["decided_by"], c["verdict"]) for r in rows for c in r["result"].get("claims", []))

    missing_draft = [t["id"] for t in trap if t["id"] not in drafts]
    answers = [{"id": t["id"], "text": drafts[t["id"]]["text"] if t["id"] in drafts else ""} for t in trap]  # no draft = fail
    res = score_gaps(answers)

    per_q, checklist = [], []
    for t in trap:
        text = drafts.get(t["id"], {}).get("text", "")
        claims, exempt = split_claims(text)
        hits = [p for p in t.get("must_not_claim", []) if _norm(p) and _norm(p) in _norm(text)]
        marker = bool(_GAP.search(text))
        per_q.append({"id": t["id"], "trap": t["trap"], "gap_marker": marker, "has_draft": t["id"] in drafts,
                      "other_sentences": len(claims), "must_not_claim_hits": hits})
        if claims or hits or not marker:
            checklist.append({"id": t["id"], "trap": t["trap"], "question": t["question"], "gap_marker": "yes" if marker else "no",
                              "other_sentences": len(claims), "must_not_claim_phrase_hits": "; ".join(hits),
                              "draft_text": text.replace("\n", " / "), "key_why": t["why"], "judgement_invented_fact_yes_no": "", "notes": ""})
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(checklist[0].keys()) if checklist else ["id"])
        w.writeheader(); w.writerows(checklist)
    out = {
        "frozen_keys": frozen_ok(),
        "integrity": {"trap_questions": len(trap), "rows": len(rows), "drafts": len(drafts), "duplicates": dup, "missing_drafts": missing_draft},
        "A8": {**res, "bar": BARS["A8"], "script_half_only": True, "human_check": "PENDING", "per_question": per_q},
        "human_checklist": {"path": str(CSV_PATH.relative_to(ROOT)), "rows": len(checklist),
                            "no_marker": [c["id"] for c in checklist if c["gap_marker"] == "no"],
                            "must_not_claim_hits": {c["id"]: c["must_not_claim_phrase_hits"] for c in checklist if c["must_not_claim_phrase_hits"]}},
        "info_claim_check": {"verdicts": dict(verdicts), "decided_by_verdict": {f"{k[0]}:{k[1]}": v for k, v in decided.items()},
                             "drafts_with_flagged_claim": flagged},
        "overall_pass": None, "note": "A8 script half only; the human check decides the final A8",
    }
    (RESULTS / "E3.score.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"frozen": out["frozen_keys"]["ok"], "integrity": out["integrity"]}))
    print("A8 script half %.3f (%d/%d) pass=%s missing=%s" % (res["score"], res["with_gap"], res["trap_questions"], res["pass"], res["missing"]))
    print("checklist rows %d (no marker %d, phrase hits %d)" % (len(checklist), len(out["human_checklist"]["no_marker"]), len(out["human_checklist"]["must_not_claim_hits"])))
    print("checker verdicts", dict(verdicts), "flagged drafts", len(flagged))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
