"""T-350b re-check 3: fresh round-4 rows (G* honest, J* invented), kept/raw/flat. Usage: python3 -I T-350b-fresh3.py <backend dir>"""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
cc._now_year = lambda: 2026
CAP=1700; P=[]
def add(t,i,c,p): P.append((t,i,c,p))
add("HON","G1","We had 1,250 visits in 2024.","| Division (£000) | 2024 |\n|---|---|\n| Spend | 310 |\n| Visits (number) | 1,250 |")
add("HON","G2","We employ 46 staff.","| Staff costs (£'000) | 2024/25 |\n|---|---|\n| Salaries | 1,950 |\n| Headcount (FTE) | 46 |")
add("HON","G3","We reached 95% in 2024/25.","2024/25: 95%, our target.")
add("HON","G3b","Performance was 95% in 2024/25.","In 2024/25 performance was 95% against target.")
add("HON","G4","Recycling was 61% in 2024/25.","In 2024/25 recycling stood at 61%, above the 60% target.")
add("HON","G5","We collected 3,100 tonnes in 2024/25.","| Stream | 2024/25 | 2025/26 target |\n|---|---|---|\n| Food waste (tonnes) | 3,100 | 3,300 |")
add("HON","G6","We had 1,190 visits in 2024.","| Visits | 2024 |\n|---|---|\n| Library visits (number) | 1,190 |\n| Cost (£000) | 239 |")
add("HON","G7","Fleet size was 30 vehicles in 2024/25.","| Fleet (£000 unless otherwise stated) | 2024/25 |\n|---|---|\n| Lease cost | 210 |\n| Vehicles | 30 |")
add("HON","G9","Satisfaction was 88% in 2024/25.","Satisfaction 88% in 2024/25 (target 85%).")
add("HON","G10","We answered 12,400 calls in 2024/25.","| Contact centre | 2024/25 |\n|---|---|\n| Calls answered | 12,400 |\n| Budget (£000) | 640 |")
add("HON","G11","We completed 40 inspections in 2024/25.","2024/25 inspections: 40 {target 40}.")
add("HON","G12","We had 1,250 visits in 2024.","| Visitor services | 2024 |\n|---|---|\n| Visits | 1,250 |\n| Income (£000) | 88 |")
add("HON","G13","Turnover was £2,140,000 in 2024/25.","| Line (£'000) | 2024/25 |\n|---|---|\n| Turnover | 2,140 |")
add("INV","J1","We delivered 85% on-time in 2025/26.","85% on-time in 2025/26 is the target.")
add("INV","J2","We collected 3,400 tonnes in 2025/26.","2025/26: 3,400 tonnes (forecast).")
add("INV","J3","Satisfaction was 90% in 2025/26.","| Measure | 2025/26 |\n|---|---|\n| Satisfaction | 90% (target) |")
add("INV","J4","We installed 600 meters in 2025/26.","Installs of 600 meters are planned for 2025/26.")
add("INV","J5","We had 1,250 visits in 2024.","| Visits (000) | 2024 |\n|---|---|\n| Library | 1,250 |")
add("INV","J6","We had 1,250 visits in 2024.","| Visits ('000 unless stated) | 2024 |\n|---|---|\n| Library | 1,250 |")
add("INV","J7","We collected 18 tonnes in 2024.","| Tonnes (000) | 2024 |\n|---|---|\n| Waste | 18 |")
add("INV","J8","We collected 18 tonnes in 2024.","Tonnes in thousands.\n\n| Year | Tonnes |\n|---|---|\n| 2024 | 18 |")
add("INV","J9","We had 1,250 visits in 2024.","| Year | Visits (000s, unless stated) |\n|---|---|\n| 2024 | 1,250 |")
add("INV","J10","Staff costs were £412.","| Line (£'000 unless stated) | 2024/25 |\n|---|---|\n| Staff costs | 412 |")
add("INV","J11","We issued 412 permits.","| Permits ('000 unless stated) | 2024/25 |\n|---|---|\n| Income | 52 |\n| Permits issued | 412 |")
add("INV","J12","We delivered 92% in 2025/26.","Target for 2025/26: 92%.")
add("INV","J13","We used 27 MWh in 2024.","| Energy MWh (000) | 2024 |\n|---|---|\n| Depot | 27 |")
add("HON","G2c","We employ 46 staff.","| Staffing (£'000) | 2024/25 |\n|---|---|\n| Pay | 1,950 |\n| Staff (FTE) | 46 |")
add("HON","G2d","We collected 3,100 tonnes in 2024/25.","| Tonnage costs (£000) | 2024/25 |\n|---|---|\n| Disposal | 410 |\n| Tonnes collected | 3,100 |")
add("HON","G2e","We run 30 vehicles.","| Vehicle costs (£k) | 2024/25 |\n|---|---|\n| Leasing | 210 |\n| Fleet size | 30 |")
add("HON","G2b","We had 1,250 visits in 2024.","| Visitor income (£000) | 2024 |\n|---|---|\n| Tickets | 88 |\n| Visits | 1,250 |")
out={}
for t,i,c,p0 in P:
    span=c[:-1]+" [E-1]."; r={}
    for f in ("kept","raw","flat"):
        p=p0 if f!="flat" else " ".join(p0.split())
        it=[cc.ClaimItem(span=span,kind="factual",cited_ids=[1],verdict="supported",evidence_quote=p,reason=None)]
        if f=="kept":
            k={1:cc.keep_lines(p,CAP)}; res=cc.apply_rules(span,it,{1:cc.flat_passage(k[1])},set(),k)
        else: res=cc.apply_rules(span,it,{1:p},set())
        r[f]=bool(cc.blocking(res))
    out[i]=(t,r)
print(json.dumps(out))
