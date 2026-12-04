# T-326 honest-cost measurement: run from products/sme-council-tender-drafting with /usr/bin/python3 eval/t326_measure.py
import json,sys,glob
sys.path.insert(0,"app/backend")
from app.tender import claimcheck as cc
lib=json.load(open("eval/replay_data/library_passages.json"))
def ptext(v): return v if isinstance(v,str) else (v.get("text") or json.dumps(v))
tot=fl=0;rows=[]
for fn in sorted(glob.glob("eval/results/L*/E*.jsonl")):
    for line in open(fn):
        r=json.loads(line); res=r.get("result") or {}
        for c in res.get("claims",[]) or []:
            if c.get("verdict")!="supported" or not c.get("cited_ids"): continue
            ps=[ptext(lib[str(i)]) for i in c["cited_ids"] if str(i) in lib]
            if not ps: continue
            tot+=1
            q=c.get("evidence_quote") or ""
            hit=cc.purpose_phrase_missing(c["span"],"\n".join(ps),cc.quote_scope(q,ps) if q else "")
            if hit: fl+=1; rows.append((fn,hit,c["span"][:160]))
print("supported claims",tot,"newly flagged",fl)
for x in rows: print(x)
