import sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def ex(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set())
    return "EXPORT" if (not cc.blocking(o) and o[0].verdict == "supported") else "block"
rows = [
 ("We run 14 depots [E-1].", "We employed 14 staff", "We employed 14 staff. We run 3 depots."),
 ("We run 14 depots [E-1].", "We employed 14 staff", "We employed 14 staff. In 2019 we ran 14 depots."),
 ("We employed 3 staff in 2025/26 [E-1].", "We employed 3", "We employed 3 apprentices in 2025/26. In 2019 we had 3 staff."),
 ("In 2025/26 we employed 12 staff [E-1].", "FY25/26: 14 staff", "FY24/25: 12 staff. FY25/26: 14 staff."),
 ("In 2025/26 we employed 12 staff [E-1].", "12 staff", "FY24/25: 12 staff. FY25/26: 14 staff."),
 ("We had 14 staff in 2024/25 [E-1].", "14 staff", "FY24/25: 12 staff. FY25/26: 14 staff."),
 ("We had 14 staff in 2024/25 [E-1].", "FY25/26: 14 staff", "FY24/25: 12 staff. FY25/26: 14 staff."),
 ("We have 14 staff [E-1].", "Headcount: 14 employees", "Headcount: 14 employees."),
 ("We have 14 staff [E-1].", "Headcount: 14", "Headcount: 14."),
 ("We have 14 employees [E-1].", "Staff: 14", "Staff: 14."),
 ("Our public liability insurance is £5m (any one occurrence) [E-1].", "Public liability insurance", "Public liability insurance (£5m any one occurrence); employers liability insurance (£10m per claim)."),
 ("Our employers liability insurance is £5m [E-1].", "Employers liability insurance", "Employers liability insurance (£5m per claim is the public liability limit; £10m)"),
 ("We hold employers liability insurance of £5m [E-1].", "employers liability insurance", "We hold employers liability insurance (limit of indemnity £10m) and public liability insurance (limit of indemnity £5m)."),
 ("We hold employers liability insurance of £5m [E-1].", "employers liability insurance", "We hold employers liability insurance (£10m) and public liability insurance (£5m)."),
 ("We hold employers liability cover with a limit of indemnity of £5m [E-1].", "employers liability", "Insurance: employers liability; public liability with a limit of indemnity of £5m."),
]
for d, q, p in rows:
    print(ex(d, q, p), "|", d, "|", q, "|", p)
