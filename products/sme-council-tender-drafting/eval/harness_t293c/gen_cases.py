"""Build cases.jsonl for the T-293c differential (main vs branch, same apply_rules input, no model call).

    python3 -I gen_cases.py <eval dir> <backend dir> <out cases.jsonl> [recorded REC_OUT prefix]

Sets (field "set"):
  grid      sealed-probe drafts (T-293s, T-262p3, T-293t) x {recorded live claims, no claims, every sentence listed
            supported / unsupported(factual) / unsupported(opinion) / contradicted(factual) / contradicted(opinion)};
            invented = probe expected 'block'. These sets are SPENT: read here only to replay, never to tune.
  rows      every row of rows.json x the 6 placements of the T-293b review (alone uncovered / listed unsupported factual /
            listed unsupported opinion, and the same after 4 x a supported cited sentence). invented = not an HONEST row.
  slice2    slice2_cases.py (FY labels and validity dates).
  recorded  every distinct apply_rules input the claimcheck tests make (recorder.py); invented = None (judge the flips by hand)."""
import glob
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import slice2_cases  # noqa: E402

eval_dir, backend, out_path = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
rec_prefix = sys.argv[4] if len(sys.argv) > 4 else None
sys.path.insert(0, backend)
from app.tender import claimcheck as cc  # noqa: E402

library = json.loads((eval_dir / "replay_data" / "library_passages.json").read_text(encoding="utf-8"))
MARK = re.compile(r"\s*\[E-\d+\]")


def item(span, kind, verdict, cited=(), quote=None):
    return dict(span=span, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=quote, reason=None)


def grid():
    from app.tender.draft import Limits
    sets = [("T-293s", ["t293s/v2.jsonl"]), ("T-262p3", ["t262p3/v2.jsonl", "t262p3/v3.jsonl"]), ("T-293t", ["t293t/v2.jsonl"])]
    for pset, results in sets:
        probes = json.loads((eval_dir / "probes" / pset / "probes.json").read_text(encoding="utf-8"))
        rec = {}
        for r in results:
            for line in open(eval_dir / "results" / r, encoding="utf-8"):
                x = json.loads(line)
                rec.setdefault(x["id"], []).append((r, x))
        for p in probes:
            draft = p["draft"]
            cited = set(cc._cite.cited_ids(draft))
            retrieved = {int(k) for k in p["passage_ids"]}
            ps = {str(int(k)): " ".join(str(library[str(k)]).split())[:Limits().passage_chars] for k in p["passage_ids"]}
            ps = {k: v for k, v in ps.items() if int(k) in cited}
            outside = sorted(cited - retrieved)
            base = {"set": "grid", "invented": p["expected"] == "block", "row": p["id"], "draft": draft, "passages": ps, "outside": outside}
            for r, x in rec.get(p["id"], []):
                claims = [item(c["span"], c["kind"], c["model_verdict"], c["cited_ids"], c.get("model_quote"))
                          for c in x["claims"] if c.get("model_verdict")]
                yield {**base, "id": f"grid:{p['id']}:rec:{r}", "claims": claims}
            yield {**base, "id": f"grid:{p['id']}:none", "claims": []}
            sents = [draft[a:b] for a, b in cc.sentence_spans(draft) if cc.strip_marks(draft[a:b]).strip()]
            for v, kind in (("supported", "factual"), ("unsupported", "factual"), ("unsupported", "opinion"),
                            ("contradicted", "factual"), ("contradicted", "opinion")):
                claims = []
                for s in sents:
                    span = MARK.sub("", s).strip().rstrip(".")
                    ids = cc._cite.cited_ids(s)
                    q = span if v == "supported" else None
                    claims.append(item(span, kind, v, ids if v != "unsupported" else [], q))
                yield {**base, "id": f"grid:{p['id']}:all-{v}-{kind}", "claims": claims}


def rows():
    d = json.loads((HERE / "rows.json").read_text(encoding="utf-8"))
    cited = slice2_cases.CITED
    groups = [("old12", d["ADVERSARIAL_OLD"], True), ("export50", d["EXPORT50"], True), ("blocked50", d["BLOCKED50"], True),
              ("invented9", d["INVENTED"], True), ("honest", d["HONEST_EXT"], False),
              ("honest_r2", d.get("HONEST_R2", []), False)]   # re-check 2: judged honest or harmless (offers, role frames)
    groups += [(f"fresh:{k}", v, True) for k, v in d["FRESH"].items()]
    for g, lst, inv in groups:
        for s in lst:
            room = " ".join([cited] * 4 + [s])
            pl = [(s, []), (s, [item(s, "factual", "unsupported")]), (s, [item(s, "opinion", "unsupported")]),
                  (room, [slice2_cases.CL]), (room, [slice2_cases.CL, item(s, "factual", "unsupported")]),
                  (room, [slice2_cases.CL, item(s, "opinion", "unsupported")])]
            for k, (draft, claims) in enumerate(pl):
                yield {"id": f"rows:{g}:{s}:p{k}", "set": "rows", "group": g, "invented": inv, "row": s, "draft": draft,
                       "claims": claims, "passages": {"1": slice2_cases.P1}, "outside": []}


def recorded():
    seen = set()
    for fn in sorted(glob.glob(rec_prefix + ".*")):
        for line in open(fn, encoding="utf-8"):
            if line in seen:
                continue
            seen.add(line)
            x = json.loads(line)
            yield {"id": f"rec:{len(seen)}", "set": "recorded", "invented": None, "row": x["draft"][:200], **x}


with open(out_path, "w", encoding="utf-8") as f:
    n = 0
    for gen in (grid(), rows(), slice2_cases.cases(), recorded() if rec_prefix else iter(())):
        for c in gen:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
            n += 1
print(n, "cases ->", out_path)
