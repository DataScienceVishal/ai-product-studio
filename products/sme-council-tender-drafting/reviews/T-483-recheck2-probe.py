import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CLAIM = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
CLAIM5K = "We have public liability insurance with a limit of indemnity of £5,000 [E-1]."
QUOTE = "public liability insurance"
def exp(tail, claim=CLAIM, src="We hold public liability insurance of £5m"):
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=QUOTE, reason=None)
    out = cc.apply_rules(claim, [c], {1: src + tail}, set())
    return not cc.blocking(out) and out[0].verdict == "supported"
rows = json.load(open(sys.argv[2]))
res = []
for r in rows:
    try:
        if r.get("claim") == "5k":
            res.append(exp(r["tail"], CLAIM5K, "We hold public liability insurance of £5,000"))
        else:
            res.append(exp(r["tail"]))
    except Exception as e:
        res.append("ERR:" + repr(e))
json.dump(res, open(sys.argv[3], "w"))
