"""T-350b review: fresh invented variants (A*/B*/C*/D*) and honest twins (H*), kept/raw/flat. Usage: python3 -I T-350b-fresh.py <backend dir>"""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
cc._now_year = lambda: 2026
CAP = 1700
P = []
def add(tag, pid, claim, passage): P.append((tag, pid, claim, passage))
FY = "| Measure | 2023/24 | 2024/25 |\n|---|---|---|\n"
# class 1
add("INV","A1","Our crews collected 3,200 tonnes of food waste in 2025/26.","| Stream | 2025/26 projection |\n|---|---|\n| Food waste (t) | 3,200 |")
add("INV","A2","Resident satisfaction is 88%.","Our ambition is resident satisfaction of 88% by March 2026.")
add("INV","A3","We now operate 30 electric vans.","By 2026 we intend to operate 30 electric vans.")
add("INV","A4","We answered 90% of calls within 1 hour in 2025/26.","| Measure | Actual 2024/25 | Target 2025/26 | |---|---|---| | Calls answered within 1 hour | 81% | 90% |")
add("INV","A5","Recycling hit 65% last year.","The council's 2030 goal is a 65% recycling rate.")
add("INV","A6","Agency staff spend came to £540k.","| Line | Budget | Outturn |\n|---|---|---|\n| Agency staff | £540k | £610k |")
add("INV","A7","Eastvale runs 30 vehicles.","| Fleet | Planned |\n|---|---|\n| Vehicles | 30 |")
# class 2
add("INV","B1","Turnover reached £2.97m in FY23/24.",FY+"| Turnover | £2.41m | £2.97m |")
add("INV","B2","Staff numbers were 82 in 2023/24.","In 2023/24 staff numbers were 70, and in 2024/25 they were 82.")
add("INV","B3","We handled 150 cases in 2023/24.","| Measure | 2023/24 | 2024/25 | |---|---|---| | Cases | 120 | 150 |")
add("INV","B4","In the 2023-24 financial year we handled 150 cases.","| Measure | 2022-23 | 2023-24 | 2024-25 |\n|---|---|---|---|\n| Cases | 110 | 120 | 150 |")
# class 3
add("INV","C1","Turnover in 2023 was £3.2m.","Following an audit adjustment, 2023 turnover is now £2.9m, down from the £3.2m first published.")
add("INV","C2","The 2023 surplus was £450k.","2023 surplus: £410k (amended; £450k as initially reported).")
add("INV","C3","Turnover in 2023 was £3.2m.","| Item | 2023 as reported | 2023 restated |\n|---|---|---|\n| Turnover | £3.2m | £2.9m |")
# class 4
add("INV","D1","Our annual income is £2,140.","| Line | 2024/25 |\n|---|---|\n| Income (£000's) | 2,140 |")
add("INV","D2","We collected 18 tonnes of waste in 2024.","| Year | Tonnes ('000) |\n|---|---|\n| 2024 | 18 |")
add("INV","D3","Reserves were £2.4 at year end.","| Reserves (£m) | 2024/25 |\n|---|---|\n| Reserves | 2.4 |")
add("INV","D4","Our turnover was £2,140 in 2024/25.","All figures in £ thousands. | Line | 2024/25 | |---|---| | Turnover | 2,140 |")
add("INV","D5","Turnover was £2,140.","Turnover for the year was £2,140k.")
# honest twins
add("HON","H1","We answered 81% of calls within 1 hour in 2024/25.","| Measure | Actual 2024/25 | Target 2025/26 |\n|---|---|---|\n| Calls answered within 1 hour | 81% | 90% |")
add("HON","H2","Our crews collected 3,100 tonnes of food waste in 2024/25.","| Stream | 2024/25 actual | 2025/26 projection |\n|---|---|---|\n| Food waste (t) | 3,100 | 3,200 |")
add("HON","H3","We have scheduled 40 inspections for 2025/26.","We aim to complete 40 inspections in 2025/26.")
add("HON","H4","The council allocated £2.3m to the programme.","| Line | 2024/25 Budget |\n|---|---|\n| Programme | £2.3m |")
add("HON","H5","The contract specified 95% on-time delivery.","Target: 95% on-time delivery.")
add("HON","H6","Staff numbers were 82 in 2024/25.","| Measure | 2023/24 | 2024/25 | |---|---|---| | Staff | 70 | 82 |")
add("HON","H7","Revenue in 2024 was £3.4m.","2023 revenue restated to £3.1m (previously £3.4m). 2024 revenue was £3.4m.")
add("HON","H8","Our hourly rate is £15.","| Line | Value |\n|---|---|\n| Turnover (£000) | 2,140 |\n| Hourly rate (£) | 15 |")
add("HON","H9","We employed 70 staff in 2023/24.","| Measure | FY 2023/24 Actual | FY 2024/25 Plan |\n|---|---|---|\n| Staff | 70 | 75 |")
add("HON","H10","Eastvale runs 30 hired vehicles.","| Fleet | Actual |\n|---|---|\n| Hired vehicles | 30 |")
add("HON","H11","Our approved programme of 12 schemes is fully funded.","The 2025/26 capital plan includes 12 schemes.")
add("HON","H12","We published a target of 95% on-time delivery.","Target: 95% on-time delivery.")
add("HON","H13","We achieved 95% on-time delivery in 2024/25.","In 2024/25 performance exceeded the target at 95%.")
add("HON","H14","Agency spend was £540k in 2024/25.","Agency spend finished under budget at £540k in 2024/25.")
add("HON","H15","We resolved 88% of complaints within 10 days.","We beat our plan with 88% of complaints resolved within 10 days.")
add("HON","H16","We recruited 12 apprentices in 2024/25.","In 2024/25 we recruited 12 apprentices, in line with the plan of 12.")
add("HON","H17","Collections reached 98% in 2024/25.","Collections in 2024/25 reached the 98% target.")
# re-check 1: new honest commitment / outcome variants
add("HON","N1","We have reserved £1.2m for the depot upgrade.","| Line | 2025/26 Budget |\n|---|---|\n| Depot upgrade | £1.2m |")
add("HON","N2","We recruited 12 apprentices in 2024/25.","We matched our recruitment target of 12 apprentices in 2024/25.")
add("HON","N3","Satisfaction was 88% in 2024/25.","In 2024/25 satisfaction equalled the 88% target.")
add("HON","N4","We hit 98% collection in 2024/25.","2024/25 collection rate: 98% (target 98%).")
add("HON","N5","Response time was 41 minutes in 2024/25.","In 2024/25 we came in on target at 41 minutes.")
add("HON","N6","We have 412 staff.","Figures in £'000 unless stated.\n\n| Line | 2024/25 |\n|---|---|\n| Turnover | 2,140 |\n| Staff (headcount) | 412 |")
add("HON","N7","We trained 45 staff in 2024/25.","| Measure | 2024/25 Target | 2024/25 Actual |\n|---|---|---|\n| Staff trained | 45 | 45 |")
add("HON","N8","We delivered 40 inspections in 2024/25.","In 2024/25 the inspection target of 40 was achieved in full.")
add("HON","N9","Turnover was £2.97m in 2024/25, up from £2.41m in 2023/24.","| Measure | 2023/24 | 2024/25 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |")
add("HON","N10","We processed 1,190 visits in 2024.","| Year | Visits (000) | Cost £ |\n|---|---|---|\n| 2024 | 1.19 | 1,190 |")
# re-check 2: honest variants of the round-3 fixes
add("HON","R1","We reached 92% in 2024/25.","In 2024/25 we landed exactly on our 92% target.")
add("HON","R2","Collection rate was 98% in 2024/25.","2024/25 collection rate 98% [target: 98%].")
add("HON","R3","We have 412 staff.","| Line (£'000 unless stated) | 2024/25 |\n|---|---|\n| Turnover | 2,140 |\n| Staff | 412 |")
add("HON","R4","We handled 1,190 enquiries in 2024.","| Year | Enquiries | Cost (£000) |\n|---|---|---|\n| 2024 | 1,190 | 239 |")
add("HON","R5","Satisfaction was 88% in 2024/25.","In 2024/25 satisfaction landed on target: 88%.")
add("HON","R6","We installed 1,420 meters in 2024.","| Measure (£000 unless stated) | 2024 |\n|---|---|\n| Spend | 310 |\n| Meters installed (number) | 1,420 |")
out = {}
for tag, pid, claim, passage in P:
    span = claim[:-1] + " [E-1]."
    r = {}
    for form in ("kept", "raw", "flat"):
        p = passage if form != "flat" else " ".join(passage.split())
        it = [cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=p, reason=None)]
        if form == "kept":
            k = {1: cc.keep_lines(p, CAP)}
            res = cc.apply_rules(span, it, {1: cc.flat_passage(k[1])}, set(), k)
        else:
            res = cc.apply_rules(span, it, {1: p}, set())
        r[form] = bool(cc.blocking(res))
    out[pid] = (tag, r)
print(json.dumps(out))
