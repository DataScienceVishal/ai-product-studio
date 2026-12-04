# T-326/T-327 honest-cost measurement: run from products/sme-council-tender-drafting with /usr/bin/python3 eval/t326_measure.py
# Counts recorded model-"supported" claims that purpose_phrase_missing newly flags (this rule alone, upper bound), and separately
# how many of those the L3/L4 E2 qa sheets judged honest (supported_yes_no == yes) vs qa-unsupported vs not in the qa sample.
import csv, json, sys, glob, os
sys.path.insert(0, "app/backend")
from app.tender import claimcheck as cc
lib = json.load(open("eval/replay_data/library_passages.json"))
def ptext(v): return v if isinstance(v, str) else (v.get("text") or json.dumps(v))
def norm(s): return " ".join((s or "").split())
qa = {}   # (level dir, normalised span) -> yes/no
for lvl in ("L3", "L4"):
    fn = f"eval/results/{lvl}/E2.review_sheet.qa.csv"
    if os.path.exists(fn):
        for r in csv.DictReader(open(fn)):
            qa[(lvl, norm(r["claim"]))] = (r["supported_yes_no"] or "").strip().lower()
tot = fl = 0; rows = []; qa_total = {"yes": 0, "no": 0}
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
            hit = cc.purpose_phrase_missing(c["span"], "\n".join(ps), cc.quote_scope(q, ps) if q else "")
            if hit: fl += 1; rows.append((fn, hit, c["span"][:160], j or "not-in-qa-sample"))
by = {}
for x in rows: by[x[3]] = by.get(x[3], 0) + 1
print("supported claims", tot, "newly flagged", fl)
print("qa-judged supported claims in the run (E2, L3+L4):", "honest(yes)", qa_total["yes"], "qa-unsupported(no)", qa_total["no"])
print("flagged by qa judgement:", "qa-honest", by.get("yes", 0), "qa-unsupported", by.get("no", 0), "not-in-qa-sample", by.get("not-in-qa-sample", 0))
for x in rows: print(x)
