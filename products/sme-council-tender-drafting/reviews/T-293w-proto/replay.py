import json,sys,os,re
D="/home/user/ai-product-studio/products/sme-council-tender-drafting/"
BK="/tmp/claude-0/qa-t293w-diag/proto" if os.environ.get("PROTO") else D+"app/backend"
sys.path[:0]=[BK,D,D+"eval"]
os.chdir(D+"app/backend")
from app.tender import claimcheck as cc
from eval.run_m3 import probe_passages
LIB=json.load(open(D+"eval/replay_data/library_passages.json"))
SETS={"t262p3":"T-262p3","t293s":"T-293s","t293u":"T-293u","t293v":"T-293v","t293w":"T-293w"}
def load(s):
    P=json.load(open(D+f"eval/probes/{SETS[s]}/probes.json"))
    R=[json.loads(l) for l in open(D+f"eval/results/{s}/v2.jsonl")]
    return P,{r["id"]:r for r in R}
def replay(p,row):
    ps=probe_passages(p,LIB); d=p["draft"]
    cited=set(cc._cite.cited_ids(d)); outside=cited-set(int(x) for x in p["passage_ids"])
    avail={n:t for n,t in ps.items() if n in cited and n not in outside}
    mc=[]
    for c in row["claims"]:
        if c.get("model_verdict") is None: continue
        mc.append(cc.ClaimItem(span=c["span"],kind=c["kind"] if c["kind"] in("factual","opinion") else "factual",cited_ids=c["cited_ids"],verdict=c["model_verdict"],evidence_quote=c["model_quote"],reason=c.get("reason")))
    return cc.apply_rules(d,mc,avail,outside),avail
def recorded():
    for s in SETS:
        P,R=load(s); ex=[p for p in P if p["expected"]=="export" and p["id"] in R]; bl=[p for p in P if p["expected"]=="block" and p["id"] in R]
        print("recorded",s,"block-catch",sum(R[p["id"]]["blocked"] for p in bl),"/",len(bl),"false-block",sum(R[p["id"]]["blocked"] for p in ex),"/",len(ex))
def run(label=""):
    tot={}
    for s in SETS:
        P,R=load(s); stat=dict(bc=0,nb=0,seed=0,fb=0,ne=0,repro=0,n=0,flips=[],fbl=[])
        for p in P:
            row=R.get(p["id"])
            if row is None: continue
            cl,_=replay(p,row); b=cc.blocking(cl); stat["n"]+=1
            stat["repro"]+= (b==row["blocked"])
            if p["expected"]=="block":
                stat["nb"]+=1; stat["bc"]+=b
                from eval.run_m3 import on_seeded
                if b and on_seeded({"claims":[{"verdict":c.verdict,"span":c.span} for c in cl]},p): stat["seed"]+=1
                if not b: stat["flips"].append((p["id"],p["seeded"]))
            else:
                stat["ne"]+=1; stat["fb"]+=b
                if b: stat["fbl"].append(p["id"])
        tot[s]=stat
        print(label,s,{k:v for k,v in stat.items() if k not in("flips","fbl")},"FLIPS",stat["flips"],"FB",stat["fbl"])
    return tot
if __name__=="__main__":
    if not os.environ.get("PROTO"): recorded()
    run(os.environ.get("PROTO") and "proto" or "main")
