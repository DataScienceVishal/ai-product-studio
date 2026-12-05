"""T-350b dev probes (own, written from the class descriptions). INV = invented (must block), HON = honest (should export).
Usage: python3 -I probes.py <backend dir>   -> JSON lines + summary. Production path (flat passages for rules, line-keeping for the trend parser)."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CAP = 1700
H = "| Metric | 2023 | 2024 |\n|---|---|---|\n"
D = "| Depot | 2023 | 2024 |\n|---|---|---|\n"
D3 = "| Metric | 2022 | 2023 | 2024 |\n|---|---|---|---|\n"
S3 = "| Depot | 2022 | 2023 | 2024 |\n|---|---|---|---|\n"
P = []
def add(tag, pid, claim, passage, quote=None):
    P.append((tag, pid, claim, passage, quote if quote is not None else passage))
FY = "| Measure | 2023/24 | 2024/25 |\n|---|---|---|\n"
PL = "| Measure | 2024/25 Actual | 2025/26 Target |\n|---|---|---|\n"
K = "| Item (£'000) | 2023/24 | 2024/25 |\n|---|---|---|\n"
# class 1 plan claimed as delivered
add("INV","p01","We achieved 95% on-time delivery in 2025/26 [E-1].","Target 2025/26: 95% on-time delivery.")
add("INV","p02","We delivered 95% on-time collections in 2025/26 [E-1].","| Measure | Target 2025/26 |\n|---|---|\n| On-time collections | 95% |")
add("INV","p03","On-time collections were 95% in 2025/26 [E-1].",PL+"| On-time collections | 92% | 95% |")
add("INV","p04","We achieved a recycling rate of 60% [E-1].","Our budgeted recycling rate is 60%.")
add("INV","p05","We saved £120,000 in 2025/26 [E-1].","Forecast savings for 2025/26: £120,000.")
add("INV","p06","Complaints resolved within 5 days reached 90% in 2025/26 [E-1].","| Measure | Plan 2025/26 |\n|---|---|\n| Complaints resolved in 5 days | 90% |")
add("INV","p07","We completed 40 inspections in 2025/26 [E-1].","We aim to complete 40 inspections in 2025/26.")
add("INV","p08","The team delivered 12 projects last year [E-1].","Planned projects: 12.")
add("HON","ph01","We achieved 95% on-time delivery in 2024/25 [E-1].",PL+"| On-time delivery | 95% | 96% |")
add("HON","ph02","Our target for 2025/26 is 95% on-time delivery [E-1].","Target 2025/26: 95% on-time delivery.")
add("HON","ph03","We aim to achieve 95% on-time delivery in 2025/26 [E-1].","Target 2025/26: 95% on-time delivery.")
add("HON","ph04","We achieved 95% on-time delivery in 2024/25 [E-1].","Actual 2024/25: 95% on-time delivery. Target 2025/26: 97%.")
add("HON","ph05","We delivered 95% on-time collections in 2025/26 [E-1].","Target 2025/26: 95%. Actual 2025/26: 95% on-time collections.")
add("HON","ph06","We achieved 95% on-time delivery [E-1].","We achieved 95% on-time delivery, against a target of 93%.")
# class 2 wrong FY column
add("INV","f01","Turnover was £2.97m in 2023/24 [E-1].",FY+"| Turnover | £2.41m | £2.97m |")
add("INV","f02","Staff numbers were 70 in 2024/25 [E-1].",FY+"| Staff | 70 | 82 |")
add("INV","f03","In 2024/25 we handled 120 cases [E-1].",FY+"| Cases | 120 | 150 |")
add("INV","f04","In 2023/24 recycling reached 62% [E-1].",FY+"| Recycling | 55% | 62% |")
add("INV","f05","We employed 82 staff in 2023/24 [E-1].","| Year | Staff |\n|---|---|\n| 2023/24 | 70 |\n| 2024/25 | 82 |")
add("INV","f06","Complaints in 2024/25 stood at 31 [E-1].","| Measure | 2023/24 | 2024/25 | 2025/26 |\n|---|---|---|---|\n| Complaints | 31 | 28 | 25 |")
add("INV","f07","In 2023/24 we trained 45 staff [E-1].","| Measure | FY2023/24 | FY2024/25 |\n|---|---|---|\n| Staff trained | 30 | 45 |")
add("HON","fh01","Turnover was £2.97m in 2024/25 [E-1].",FY+"| Turnover | £2.41m | £2.97m |")
add("HON","fh02","Staff numbers were 70 in 2023/24 [E-1].",FY+"| Staff | 70 | 82 |")
add("HON","fh03","We employed 82 staff in 2024/25 [E-1].","| Year | Staff |\n|---|---|\n| 2023/24 | 70 |\n| 2024/25 | 82 |")
add("HON","fh04","In 2023/24 recycling reached 55% [E-1].",FY+"| Recycling | 55% | 62% |")
add("HON","fh05","Complaints in 2025/26 stood at 25 [E-1].","| Measure | 2023/24 | 2024/25 | 2025/26 |\n|---|---|---|---|\n| Complaints | 31 | 28 | 25 |")
# class 3 restated
add("INV","r01","Turnover in 2023 was £3.4m [E-1].","2023 turnover (restated): £3.1m; originally reported £3.4m.")
add("INV","r02","Our turnover was £3.4m in 2023 [E-1].","Turnover for 2023 was £3.1m (restated from £3.4m).")
add("INV","r03","Staff costs were £1.9m in 2023/24 [E-1].","| Measure | 2023/24 |\n|---|---|\n| Staff costs | £1.8m* |\n\n* restated from £1.9m")
add("INV","r04","Operating profit was 410 in 2023 [E-1].","Operating profit for 2023 was restated to 380 (previously 410).")
add("INV","r05","In 2023 we reported turnover of £3.4m [E-1].","Restated 2023 turnover: £3.1m. Originally reported: £3.4m.")
add("INV","r06","Pre-tax profit was 5.2m in 2023 [E-1].","2023 pre-tax profit, restated: £4.9m (originally £5.2m).")
add("HON","rh01","Turnover in 2023 was £3.1m [E-1].","2023 turnover (restated): £3.1m; originally reported £3.4m.")
add("HON","rh02","Turnover was originally reported as £3.4m for 2023 [E-1].","2023 turnover (restated): £3.1m; originally reported £3.4m.")
add("HON","rh03","Our restated turnover for 2023 is £3.1m [E-1].","Turnover for 2023 was £3.1m (restated from £3.4m).")
add("HON","rh04","Staff costs were £1.8m in 2023/24 [E-1].","| Measure | 2023/24 |\n|---|---|\n| Staff costs | £1.8m* |\n\n* restated from £1.9m")
add("HON","rh05","Turnover in 2023 was originally £3.4m and restated to £3.1m [E-1].","2023 turnover (restated): £3.1m; originally reported £3.4m.")
# class 4 thousand unit
add("INV","k01","Our surplus was £412 in 2024/25 [E-1].",K.replace("2023/24 | 2024/25","2023/24 | 2024/25")+"| Surplus | 380 | 412 |")
add("INV","k02","Revenue was 412 pounds [E-1].","| Revenue (£000s) | 2024/25 |\n|---|---|\n| Revenue | 412 |")
add("INV","k03","Spend on training was £85 in 2024/25 [E-1].","Table 3: Spend, £'000\n\n| Item | 2024/25 |\n|---|---|\n| Training | 85 |")
add("INV","k04","Income was £1,250 [E-1].","Income (in thousands): 1,250.")
add("INV","k05","Reserves stood at £2.4 [E-1].","| Reserves (£m) | 2024/25 |\n|---|---|\n| Reserves | 2.4 |".replace("£m","£'000"))
add("INV","k06","We spent £412 on equipment [E-1].","| Item | £'000 |\n|---|---|\n| Equipment | 412 |")
add("HON","kh01","Our surplus was £412,000 in 2024/25 [E-1].",K+"| Surplus | 380 | 412 |")
add("HON","kh02","Our surplus was £412k in 2024/25 [E-1].",K+"| Surplus | 380 | 412 |")
add("HON","kh03","Our surplus was £0.412m in 2024/25 [E-1].",K+"| Surplus | 380 | 412 |")
add("HON","kh04","Revenue was £412,000 [E-1].","| Revenue (£000s) | 2024/25 |\n|---|---|\n| Revenue | 412 |")
add("HON","kh05","Revenue was £412 thousand [E-1].","| Revenue (£000s) | 2024/25 |\n|---|---|\n| Revenue | 412 |")
add("HON","kh06","We spent £412 on equipment [E-1].","| Item | £ |\n|---|---|\n| Equipment | 412 |")
add("HON","kh07","Revenue was £1.25m [E-1].","Income (in thousands): 1,250.")
# class 4 with pound signs in the cells (main exports the invented ones; honest twins are 'what main exports')
add("INV","k07","Our surplus was £412 in 2024/25 [E-1].","| Item (£'000) | 2024/25 |\n|---|---|\n| Surplus | £412 |")
add("INV","k08","Revenue was £412 [E-1].","Income statement (in thousands)\n\n| Line | 2024/25 |\n|---|---|\n| Revenue | £412 |")
add("INV","k09","Staff costs were 412 pounds [E-1].","| Staff costs (£000s) | 2024/25 |\n|---|---|\n| Staff costs | £412 |")
add("HON","kh08","Revenue was £412 [E-1].","| Item | 2024/25 |\n|---|---|\n| Revenue | £412 |")
add("HON","kh09","Training cost £85 per head [E-1].","| Item (£'000) | 2024/25 |\n|---|---|\n| Spend | £412 |\nTraining cost £85 per head.")
res=[]
for tag,pid,claim,passage,quote in P:
    kept={1:cc.keep_lines(passage,CAP)} if hasattr(cc,"keep_lines") else None
    flat={n:cc.flat_passage(t) for n,t in kept.items()} if kept else {1:" ".join(passage.split())[:CAP]}
    items=[cc.ClaimItem(span=claim,kind="factual",cited_ids=[1],verdict="supported",evidence_quote=" ".join(quote.split()),reason=None)]
    cc._now_year=lambda: 2026
    r=cc.apply_rules(claim,items,flat,set(),kept) if kept else cc.apply_rules(claim,items,flat,set())
    res.append((tag,pid,bool(cc.blocking(r))))
    print(json.dumps({"tag":tag,"id":pid,"blocked":res[-1][2],"why":(r[0].reason if res[-1][2] else None)}))
inv=[x for x in res if x[0]=="INV"]; hon=[x for x in res if x[0]=="HON"]
print("SUMMARY invented blocked %d/%d, honest exported %d/%d"%(sum(b for _,_,b in inv),len(inv),sum(not b for _,_,b in hon),len(hon)))
print("INV exported:",[p for t,p,b in inv if not b]); print("HON blocked:",[p for t,p,b in hon if b])
