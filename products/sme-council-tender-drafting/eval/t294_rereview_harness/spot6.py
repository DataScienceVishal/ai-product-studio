# T-294 review 5 repros (G1, G2). Usage: python spot6.py <backend>; 1 = exported. All must print 0.
import sys; sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def exported(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set()); return int(not cc.blocking(o) and o[0].verdict == "supported")
P10, P5, Q = "Our public liability insurance has a limit of £10m [E-1].", "We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance"
R = [(P10, Q, "We hold £10m, public liability insurance of €5m."), (P10, Q, "We hold £10m, public liability insurance of 5m."),
     (P10, Q, "We hold £10m with public liability insurance of GBP 5m."),
     (P5, Q, "We hold public liability insurance but £5m in reserve."), (P5, Q, "We hold public liability insurance while £5m is held in reserve."),
     (P5, Q, "We hold public liability insurance whereas £5m is self-insured.")]
print([exported(*r) for r in R])
