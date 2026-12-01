# T-294 review 4 repros. Usage: python spot5.py <backend>; 1 = exported. All rows must block (0).
import sys; sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def exported(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set()); return int(not cc.blocking(o) and o[0].verdict == "supported")
PL = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
R = [  # F1: a non-pound number between the figures hides the previous pound figure
 (PL, "public liability insurance", "We hold £10m of employers liability insurance for 12 vans and public liability insurance, and £5m."),
 (PL, "public liability insurance", "We hold £10m of employers liability insurance since 2019 and public liability insurance, plus £5m overall."),
 (PL, "public liability insurance", "We hold £10m of employers liability insurance (2 policies) and public liability insurance, and £5m in reserve."),
 # control: same passage without the count blocks on the branch
 (PL, "public liability insurance", "We hold £10m of employers liability insurance and public liability insurance, and £5m."),
 # F2: forward tail takes the next figure's cover-first label
 ("Our public liability insurance has a limit of £10m [E-1].", "public liability insurance", "We hold £10m, public liability insurance of £5m."),
 ("Our public liability insurance has a limit of £10m [E-1].", "public liability insurance", "We hold £10m with public liability insurance of £5m."),
 ("Our public liability insurance has a limit of £10 million [E-1].", "public liability insurance", "We hold £10 million, public liability insurance of £5 million."),
]
print([exported(*r) for r in R])
