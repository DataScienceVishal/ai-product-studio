# T-294 review 6 repros (H1 adverb gap hands the figure to the next cover, H2 G1 lets the back cover win, H3 allowlisted words
# in a non-limit role). Usage: python spot7.py <backend>; 1 = exported. All must print 0.
import sys; sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def exported(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set()); return int(not cc.blocking(o) and o[0].verdict == "supported")
EL5 = "We have employers liability insurance with a limit of indemnity of £5m [E-1]."
PL5 = "We have public liability insurance with a limit of indemnity of £5m [E-1]."
PL10 = "We have public liability insurance with a limit of indemnity of £10m [E-1]."
E, P = "employers liability insurance", "public liability insurance"
R = [(EL5, E, "We hold public liability insurance currently £5m, employers liability insurance too."),
     (EL5, E, "We hold public liability insurance approximately £5m employers liability insurance."),
     (EL5, E, "We hold public liability insurance (about £5m) employers liability insurance."),
     (PL10, P, "We hold public liability insurance: £10m employers liability insurance in 2024."),
     (PL10, P, "We hold public liability insurance at £10m employers liability insurance for 12 vans."),
     (PL5, P, "We hold public liability insurance with a £5m excess."),
     (PL5, P, "We hold public liability insurance with £5m in reserve."),
     (PL5, P, "We hold public liability insurance for the £5m contract."),
     (PL5, P, "We hold public liability insurance with an excess of £5m.")]
print([exported(*r) for r in R])
