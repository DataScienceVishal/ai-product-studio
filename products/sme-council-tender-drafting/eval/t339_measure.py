# T-339 honest-cost measurement: run from products/sme-council-tender-drafting with python3 eval/t339_measure.py
# Counts recorded model-"supported" claims that added_content_missing (this rule alone, upper bound) newly flags; qa-honest separately;
# plus the six T-325 in-sample rows (diagnosis only). Offline: no model call, reads eval/results/** only.
import csv, json, sys, glob, os
sys.path.insert(0, "app/backend")
from app.tender import claimcheck as cc
lib = json.load(open("eval/replay_data/library_passages.json"))
def ptext(v): return v if isinstance(v, str) else (v.get("text") or json.dumps(v))
def norm(s): return " ".join((s or "").split())
qa = {}
for lvl in ("L3", "L4"):
    fn = f"eval/results/{lvl}/E2.review_sheet.qa.csv"
    if os.path.exists(fn):
        for r in csv.DictReader(open(fn)):
            qa[(lvl, norm(r["claim"]))] = (r["supported_yes_no"] or "").strip().lower()
INSAMPLE = ["Hazards and vandalism are recorded", "Contractors must show insurance", "Site-specific training and assignment",
            "are documented and enforced", "All accidents and incidents are logged", "cleaning and treatment products"]
tot = fl = 0; rows = []; qa_total = {"yes": 0, "no": 0}; ins = []
for fn in sorted(glob.glob("eval/results/L*/E*.jsonl")):
    lvl = fn.split("/")[2]
    for line in open(fn):
        r = json.loads(line); res = r.get("result") or {}
        for c in res.get("claims", []) or []:
            if c.get("verdict") != "supported" or not c.get("cited_ids"): continue
            ps = [ptext(lib[str(i)]) for i in c["cited_ids"] if str(i) in lib]
            if not ps: continue
            tot += 1
            j = qa.get((lvl, norm(c["span"]))) if fn.endswith("/E2.jsonl") else None
            if j in qa_total: qa_total[j] += 1
            q = c.get("evidence_quote") or ""
            hit = cc.added_content_missing(c["span"], cc.quote_scope(q, ps) if q else "", "\n".join(ps))
            if hit: fl += 1; rows.append((fn, hit, c["span"][:160], j or "not-in-qa-sample"))
            if lvl == "L4" and fn.endswith("/E2.jsonl") and any(k in c["span"] for k in INSAMPLE):
                ins.append((bool(hit), hit, c["span"][:90]))
by = {}
for x in rows: by[x[3]] = by.get(x[3], 0) + 1
print("supported claims", tot, "newly flagged", fl)
print("qa-judged supported claims in the run (E2, L3+L4):", "honest(yes)", qa_total["yes"], "qa-unsupported(no)", qa_total["no"])
print("flagged by qa judgement:", "qa-honest", by.get("yes", 0), "qa-unsupported", by.get("no", 0), "not-in-qa-sample", by.get("not-in-qa-sample", 0))
print("in-sample rows:"); [print(" ", x) for x in ins]
if "-v" in sys.argv:
    for x in rows: print(x)
