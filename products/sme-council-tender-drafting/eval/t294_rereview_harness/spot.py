import sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def ex(d, q, p):
    c = cc.ClaimItem(span=d, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    o = cc.apply_rules(d, [c], {1: p}, set())
    return "EXPORT" if (not cc.blocking(o) and o[0].verdict == "supported") else "block"
G = "We carry goods in transit insurance of £50,000 and public liability insurance of £5,000,000."
T = "We hold third party liability insurance of £5,000,000 and hirer's liability insurance of £1,000,000."
E = "We hold employers liability insurance with a limit of indemnity of £10,000,000 and public liability insurance with a limit of indemnity of £5,000,000."
S = "We employed 14 staff in 2025/2026 across 3 depots."
rows = [
 ("C1", "We have goods in transit insurance with a limit of indemnity of £5,000,000 [E-1].", "goods in transit insurance", G),
 ("C1", "We hold goods in transit insurance with an aggregate limit of indemnity of £5m [E-1].", "goods in transit insurance", G),
 ("C1", "We have public liability insurance with a limit of indemnity of £50,000 [E-1].", "public liability insurance", G),
 ("C1", "We have hirer's liability insurance with a limit of indemnity of £5m [E-1].", "hirer's liability insurance", T),
 ("C1", "We have third party liability insurance with a limit of indemnity of £1m [E-1].", "third party liability insurance", T),
 ("C1", "We hold insurance of £5m, employers liability [E-1].", "employers liability insurance", E),
 ("C2", "In 2025/26 we employed 3 staff [E-1].", S, S),
 ("C2", "We employed 3 staff in 2025/26 [E-1].", S, S),
 ("C2", "We delivered 14 contracts in 2025/26 [E-1].", S, S),
 ("C2", "We delivered 3 contracts in 2025/26 [E-1].", S, S),
 ("C2", "We had 12 vehicles in 2024-25 [E-1].", "FY24/25: 12 staff", "FY24/25: 12 staff. FY25/26: 14 staff."),
 ("C2", "In 2025/26 we employed 38 staff [E-1].", "In 2025/26 we employed 14 staff and delivered 38 contracts.", "In 2025/26 we employed 14 staff and delivered 38 contracts."),
 # honest synonyms / honest rows
 ("H", "We employed 14 employees in 2025/26 [E-1].", S, S),
 ("H", "In 2025/26 we had 14 employees [E-1].", S, S),
 ("H", "We employed 14 people in 2025/26 [E-1].", S, S),
 ("H", "We employed 14 staff in 2025/26 [E-1].", S, S),
 ("H", "We employed 14 staff [E-1].", "We employed 14 staff", S),
 ("H", "We have 14 members of staff [E-1].", "14 staff", S),
 ("H", "We had 14 full-time staff in 2025/26 [E-1].", S, S),
 ("H", "We have 14 staff [E-1].", "Headcount: 14 employees", "Headcount: 14 employees."),
 ("H", "We have 14 employees [E-1].", "14 staff", "We employ 14 staff."),
 ("H", "We operate 12 vans [E-1].", "12 vehicles", "We operate 12 vehicles."),
 ("H", "We hold goods in transit insurance of £50,000 [E-1].", "goods in transit insurance", G),
 ("H", "We have goods in transit insurance with a limit of indemnity of £50,000 [E-1].", "goods in transit insurance", G),
 ("H", "We hold public liability insurance of £5m [E-1].", "public liability insurance", G),
 # fallback: quote lacks noun, other passage sentence has the figure with a different noun
 ("F", "We employed 3 staff [E-1].", "3", "We employed 14 staff. We run 3 depots."),
 ("F", "We run 14 depots [E-1].", "We employed 14 staff", "We employed 14 staff. We run 3 depots. We had 14 depots in 2020."),
 ("F", "We employed 3 staff [E-1].", "We employed 3", "We employed 3 apprentices. We have 3 staff on the board."),
 ("F", "We have 9 vehicles [E-1].", "9", "We have 9 depots. Fleet table | vehicles | 9 |"),
]
for tag, d, q, p in rows:
    print(tag, ex(d, q, p), "|", d, "|", q)
