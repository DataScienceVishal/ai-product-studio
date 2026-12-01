import sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def ex(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set())
    return "EXPORT" if (not cc.blocking(o) and o[0].verdict == "supported") else "block"
SN = "Staff numbers: 14 in 2025/26 and 12 in FY24/25."
V = "We operated 14 vehicles and employed 3 staff in FY25/26."
T = "| Year | Staff | Contracts |\n| 2025/26 | 14 | 3 |\n| FY24/25 | 12 | 30 |"
D = "We employed 14 staff in 2025/26 across 3 depots."
rows = [
 ("We employed 14 staff in 2024-25 [E-1].", SN, SN),
 ("We employed 14 staff in FY24/25 [E-1].", SN, SN),
 ("We had 14 staff in 2025–26 [E-1].", "We operated 14 vehicles", V),
 ("We had 14 staff in FY25/26 [E-1].", "We operated 14 vehicles", V),
 ("In 2024-25 we employed 14 staff [E-1].", T, T),
 ("In FY24/25 we employed 14 staff [E-1].", T, T),
 ("Our headcount in FY25/26 was 3 [E-1].", D, D),
 ("Our headcount in 2025/26 was 3 [E-1].", D, D),
]
for d, q, p in rows: print(ex(d, q, p), "|", d, "|", q.replace("\n"," / "), "|", p.replace("\n"," / "))
