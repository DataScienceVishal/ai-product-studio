import sys, json, multiprocessing as mp
backend, probes, out = sys.argv[1:4]
sys.path.insert(0, backend)
from app.tender import claimcheck as cc
def one(p):
    d, q, ps = p["d"], p["q"], p["p"]
    try:
        c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
        o = cc.apply_rules(d, [c], {1: ps}, set())
        return 1 if (not cc.blocking(o) and o[0].verdict == "supported") else 0
    except Exception as e:
        return -1
if __name__ == "__main__":
    P = [json.loads(l) for l in open(probes)]
    with mp.Pool(2) as pool:
        r = pool.map(one, P, chunksize=200)
    json.dump(r, open(out, "w"))
    print(len(r), "exceptions", r.count(-1))
