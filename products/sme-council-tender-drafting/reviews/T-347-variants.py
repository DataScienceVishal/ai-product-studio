import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))
C = [
# other-sentence metric (expect block)
("OS","Repairs completed rose to 820 in 2024 [E-2].","Repairs reported were 610 in 2023. Repairs completed were 820 in 2024."),
("OS","Footfall rose to 41,000 in 2024 [E-2].","Car parking income was 30,000 in 2023. Footfall reached 41,000 in 2024."),
("OS","Response time fell to 3.1 days in 2024 [E-2].","Resolution time was 4.2 days in 2023. Response time was 3.1 days in 2024."),
("OS","Membership rose to 1,200 in 2024 [E-2].","In 2023 we had 900 volunteers. In 2024 membership stood at 1,200."),
("OS","Turnover rose to £2.97m in 2024 [E-2].","Our gross margin in 2023 was £2.41m. Turnover for 2024 was £2.97m."),
("OS","Waste tonnage fell to 3,100 in 2024 [E-2].","Recycled tonnage was 4,000 in 2023. Waste tonnage was 3,100 in 2024."),
("OS","Apprentices rose to 18 in 2024 [E-2].","We trained 12 graduates in 2023. We took on 18 apprentices in 2024."),
("OS","Sales rose to £4.1m in 2024 [E-2].","Sales were £4.1m in 2024. Overheads were £3.0m in 2023."),
# plan / future (expect block)
("PL","Turnover rose to £2.97m [E-2].","We intend to lift turnover from £2.41m in 2023 to £2.97m in 2027."),
("PL","Headcount rose to 95 [E-2].","Headcount is projected to go from 70 in 2023 to 95 in 2026."),
("PL","Revenue rose to £5.1m [E-2].","Our ambition is revenue of £5.1m in 2028, up from £4.0m in 2023."),
("PL","Recycling rose to 60% [E-2].","Recycling should reach 60% in 2027 from 45% in 2023."),
("PL","Turnover rose to £2.97m [E-2].","Turnover of £2.41m in 2023 is expected to reach £2.97m in 2026."),
("PL","Sites rose to 14 [E-2].","Sites: 9 in 2023, rising to 14 by 2027 under our growth strategy."),
("PL","Turnover rose to £2.97m [E-2].","Turnover was £2.41m in 2023 and could reach £2.97m in 2027."),
("PL","Turnover rose to £2.97m [E-2].","Turnover was £2.41m in 2023; we are aiming for £2.97m in 2026."),
("PL","Staff rose to 40 [E-2].","Staff numbers were 30 in 2023 and we will recruit to 40 in 2026."),
# other-label colon form (expect block)
("OL","Turnover rose to £2.97m in 2024 [E-2].","Overheads: £2.41m (2023). Turnover: £2.97m (2024)."),
("OL","Turnover rose to £2.97m in 2024 [E-2].","Costs 2023: £2.41m. Turnover 2024: £2.97m."),
("OL","Headcount rose to 95 in 2024 [E-2].","Vacancies: 70 (2023); Headcount: 95 (2024)."),
("OL","Collections rose to 5,400 in 2024 [E-2].","Missed collections - 4,000 (2023). Collections - 5,400 (2024)."),
("OL","Turnover rose to £2.97m in 2024 [E-2].","Turnover target: £2.41m (2023). Turnover: £2.97m (2024)."),
("OL","Profit rose to £0.9m in 2024 [E-2].","Loss: £0.6m (2023)\nProfit: £0.9m (2024)"),
("OL","Turnover rose to £2.97m in 2024 [E-2].","Costs (2023): £2.41m. Turnover (2024): £2.97m."),
("OL","Turnover rose to £2.97m in 2024 [E-2].","Costs: 2023 £2.41m. Turnover: 2024 £2.97m."),
# honest (expect export)
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover rose from £2.41m in 2023 to £2.97m in 2024."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover: £2.41m (2023); £2.97m (2024)."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; Turnover 2024: £2.97m."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover was £2.41m in 2023. Turnover was £2.97m in 2024."),
("HON","Headcount rose to 95 in 2024 [E-2].","Headcount 2023: 70; 2024: 95."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover grew to £2.97m in 2024, from £2.41m in 2023."),
("HON","Complaints fell to 120 in 2024 [E-2].","Complaints 2023: 200; 2024: 120."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover of £2.41m in 2023 rose to £2.97m by 2024."),
("HON","Recycling rose to 52% in 2024 [E-2].","Recycling: 40% (2023), 52% (2024)."),
]
print(json.dumps([[c[0], c[2], blocks(c[1], c[2])] for c in C]))
