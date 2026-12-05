import sys, json, time
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))
C = [
# honest council rows (expect export)
("HON","Planning applications decided rose to 1,200 in 2024 [E-2].","Planning applications decided rose from 950 in 2023 to 1,200 in 2024."),
("HON","Planning applications decided rose to 1,200 in 2024 [E-2].","Planning applications decided 2023: 950; 2024: 1,200."),
("HON","Scheduled collections rose to 5,400 in 2024 [E-2].","Scheduled collections 2023: 4,000; 2024: 5,400."),
("HON","Project pipeline value rose to £3.1m in 2024 [E-2].","Project pipeline value 2023: £2.2m; 2024: £3.1m."),
("HON","Targets met rose to 18 in 2024 [E-2].","Targets met 2023: 12; 2024: 18."),
("HON","Turnover rose to £2.97m by 2024 [E-2].","Turnover: £2.41m in 2023; £2.97m by 2024."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover: £2.41m in 2023; £2.97m by 2024."),
("HON","Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; 2024: £2.97m (by 2024 year end)."),
("HON","Budget savings rose to £400k in 2024 [E-2].","Budget savings rose from £250k in 2023 to £400k in 2024."),
("HON","Housing repairs completed rose to 820 in 2024 [E-2].","Housing repairs completed were 610 in 2023 and 820 in 2024."),
# fresh invented: wrong metric with qualifier
("INV","Complaints resolved rose to 640 in 2024 [E-2].","Complaints received were 480 in 2023. Complaints resolved were 640 in 2024."),
("INV","Bins emptied rose to 9,800 in 2024 [E-2].","Bins missed were 7,100 in 2023. Bins emptied were 9,800 in 2024."),
("INV","Visitors rose to 52,000 in 2024 [E-2].","Online visitors were 38,000 in 2023. Visitors were 52,000 in 2024."),
("INV","Net income rose to £1.3m in 2024 [E-2].","Gross income was £0.9m in 2023. Net income was £1.3m in 2024."),
("INV","Staff rose to 64 in 2024 [E-2].","Agency staff: 41 (2023). Staff: 64 (2024)."),
# plan read as past trend
("INV","Recycling rose to 55% [E-2].","Recycling was 42% in 2023 and may reach 55% in 2026."),
("INV","Members rose to 900 [E-2].","Members were 600 in 2023; our strategy is to grow to 900 in 2028."),
("INV","Turnover rose to £3.4m [E-2].","Turnover was £2.41m in 2023 and is due to hit £3.4m in 2027."),
# future year
("INV","Sites rose to 22 [E-2].","Sites: 15 in 2023, 22 in 2029."),
("INV","Jobs created rose to 140 [E-2].","Jobs created: 90 (2024), 140 (2030)."),
("INV","Turnover rose to £4m [E-2].","Turnover rose from £2.41m in 2023 to £4m in 2028."),
("INV","Recycling rose to 60% [E-2].","Recycling rises from 45% in 2023 to 60% by 2027."),
]
out=[]
for t,c,q in C:
    t0=time.time(); b=blocks(c,q); out.append([t,q,b,round(time.time()-t0,3)])
print(json.dumps(out))
