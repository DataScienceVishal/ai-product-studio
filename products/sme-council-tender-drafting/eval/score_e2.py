"""Score the live E2 drafting results (A4, A7 mechanically; A5/A6c review sheet generated, not judged). Read-only on inputs.

A4 uses eval.score.score_traceability; live_ids are the passages of the fresh demo tenant (recomputed with the app's own
chunker, as tests/test_tender_eval_keys.py does). A7 uses eval.score.score_word_limits. A5 and A6c need a person: the sheet is
written by eval.sample with A5_SEED, judgement columns left blank. A6a is E4 and A8 is E3, so neither is scored here.
Run: cd products/sme-council-tender-drafting && PYTHONPATH=$PWD:$PWD/app/backend python3.13 -m eval.score_e2
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from eval import sample, seed as SD
from eval.score import BARS, claims_of, score_traceability, score_word_limits, split_claims
from eval.score_e1 import KEYS, RESULTS, ROOT, frozen_ok

_CITE = re.compile(r"\[E-(\d+)\]")
SHEET = RESULTS / "E2.review_sheet.csv"


def passages() -> dict[int, tuple[str, int, str]]:
    from app.tender.chunking import chunk_pages
    from app.tender.ingest import run_worker
    out, n = {}, 1
    for d in SD.evidence_docs(SD.EVIDENCE_DIR):
        res = run_worker("txt", d.read_bytes(), 500)
        assert res["ok"], d.name
        for i, p in enumerate(chunk_pages(res["pages"]), start=1):
            out[n] = (d.name, i, p.text)
            n += 1
    return out


def load(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    psg = passages()
    live = sorted(psg)
    rows = load(RESULTS / "E2.jsonl")
    drafts = [r["draft"] for r in load(RESULTS / "E2.drafts.jsonl")]
    items = [r["item"] for r in rows]
    dup = [k for k, v in Counter(items).items() if v > 1]
    packs = Counter(i.split(":")[1] for i in items)
    ds = [{"id": d["id"], "text": d["text"], "retrieved_ids": d["retrieved_ids"], "live_ids": live,
           "word_limit": d.get("word_limit")} for d in drafts]
    a4 = score_traceability(ds)
    a7 = score_word_limits(ds)
    # A7 cross-check against the key limits (a draft's limit must be the key's limit for its question)
    mism = []
    for d in drafts:
        pack, ref = d["id"].rsplit(":", 1)
        key = {i["ref"]: i for i in json.loads((KEYS / f"{pack}.json").read_text(encoding="utf-8"))["items"]}
        if ref in key and key[ref].get("word_limit") != d.get("word_limit"):
            mism.append({"draft": d["id"], "key": key[ref].get("word_limit"), "draft_limit": d.get("word_limit")})
    # review sheet: A5 draws from cited claims only; exempt gap sentences go in a separate block
    cited = []
    for d in drafts:
        for i, c in enumerate(claims_of(d["text"])):
            ids = [int(n) for n in _CITE.findall(c)]
            if ids:
                cited.append({"id": f"{d['id']}#{i:03d}", "draft": d["id"], "claim": c, "cited": ids,
                              "passage_text": "\n---\n".join(f"[E-{n}] ({psg[n][0]} #{psg[n][1]}) {psg[n][2]}" for n in ids if n in psg)})
    gaprows = sample.gap_exempt_rows([{"id": d["id"], "text": d["text"]} for d in drafts])
    n_a5 = sample.write_sheet(cited, SHEET, gap_exempt=gaprows)
    # informational: the model checker's own verdicts on these drafts (not a bar)
    verdicts = Counter(c["verdict"] for r in rows for c in r["result"].get("claims", []))
    flagged_drafts = sorted({r["result"]["id"] for r in rows if any(c["verdict"] in ("unsupported", "contradicted")
                                                                    for c in r["result"].get("claims", []))})
    flags = Counter(f if isinstance(f, str) else json.dumps(f, sort_keys=True) for d in drafts for f in d.get("flags", []))
    out = {
        "frozen_keys": frozen_ok(),
        "integrity": {"rows": len(rows), "drafts": len(drafts), "duplicates": dup, "per_pack": dict(packs),
                      "live_passages": len(live), "retrieved_outside_live": sorted({i for d in drafts for i in d["retrieved_ids"] if i not in psg})},
        "A4": {**{k: a4[k] for k in ("score", "claims", "resolved", "pass", "gap_exempt", "gap_exempt_share")}, "bar": BARS["A4"],
               "failures": a4["failures"], "gap_exempt_sentences": a4["gap_exempt_sentences"]},
        "A7": {**a7, "bar": BARS["A7"], "key_limit_mismatches": mism, "unscored_no_limit": len(ds) - a7["scored"]},
        "A5": {"status": "PENDING human review", "bar": 0.90, "seed": sample.A5_SEED, "population_cited_claims": len(cited),
               "sheet_rows_A5": n_a5, "sheet_rows_gap_exempt_A6c_only": len(gaprows), "sheet": str(SHEET.relative_to(ROOT))},
        "A6c": {"status": "PENDING human review", "bar": "0 unsupported or contradicted found by a human"},
        "A6a": {"status": "not E2 (E4)"}, "A8": {"status": "not E2 (E3 trap set)"},
        "info_model_checker_verdicts": dict(verdicts), "info_drafts_with_flagged_claim": flagged_drafts,
        "info_draft_flags": dict(flags),
        "overall_pass": None, "note": "A5 and A6c pending; A4 and A7 are the only mechanical E2 bars",
    }
    (RESULTS / "E2.score.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"frozen": out["frozen_keys"]["ok"], "integrity": out["integrity"]}))
    print("A4 %.4f (%d/%d) pass=%s exempt=%d (%.3f)" % (a4["score"], a4["resolved"], a4["claims"], a4["pass"], a4["gap_exempt"], a4["gap_exempt_share"] or 0))
    for f in a4["failures"][:10]:
        print("  A4 fail", f["draft"], f["reason"], f["claim"][:120])
    print("A7 %s (%d scored, %d over) pass=%s; key mismatches %d" % (a7["score"], a7["scored"], len(a7["over"]), a7["pass"], len(mism)))
    print("sheet rows A5 %d (population %d) + gap %d" % (n_a5, len(cited), len(gaprows)))
    print("checker verdicts", dict(verdicts), "flagged drafts", len(flagged_drafts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
