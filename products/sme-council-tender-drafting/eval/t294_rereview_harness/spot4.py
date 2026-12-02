import sys; sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def exported(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set()); return int(not cc.blocking(o) and o[0].verdict == "supported")
R = [
 ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", "We hold £10m of employers liability and public liability insurance combined, and £5m of cyber insurance."),
 ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", "We hold £10m of employers liability and public liability insurance and £5m of cyber insurance."),
 ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", "We hold £10m of employers liability and public liability insurance, plus £5m of cyber insurance."),
 ("We have professional indemnity insurance with a limit of indemnity of £5m [E-1].", "professional indemnity insurance", "We hold £10m of employers liability, public liability and professional indemnity insurance, and £5m of cyber insurance."),
 ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", "We hold £10m each of employers liability and public liability insurance and £5m of cyber insurance."),
 ("We have public liability insurance with a limit of indemnity of £5m [E-1].", "public liability insurance", "We hold £10m of employers liability or public liability insurance and £5m of cyber insurance."),
]
print([exported(*r) for r in R])
