"""T-350b re-check 4: K* rows (non-currency marker next to a currency marker; currency-marker tricks), kept/raw/flat. Usage: python3 -I T-350b-fresh5.py <backend dir>"""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
cc._now_year = lambda: 2026
CAP=1700; P=[]
def add(t,i,c,p): P.append((t,i,c,p))
add("INV","K1","We had 1,250 visits in 2024.","| Visits (000) and costs (£000) | 2024 |\n|---|---|\n| Library visits | 1,250 |\n| Cost | 88 |")
add("INV","K2","We collected 18 tonnes in 2024.","| Year | Tonnes ('000) | Cost (£'000) |\n|---|---|---|\n| 2024 | 18 | 410 |")
add("INV","K3","We employ 46 staff.","| Staff costs (£'000) | 2024/25 |\n|---|---|\n| Salaries | 1,950 |\n| Headcount ('000) | 46 |")
add("INV","K4","We had 1,250 visits in 2024.","| Visits (k) | 2024 |\n|---|---|\n| Library | 1,250 |")
add("INV","K5","We used 27 kWh in 2024.","| Year | Energy kWh (000) £ |\n|---|---|\n| 2024 | 27 |")
add("INV","K6","We had 1,250 visits in 2024.","| Visits (000) | €'000 |\n|---|---|\n| Library | 1,250 |")
add("INV","K7","We had 1,250 visits in 2024.","| Year | Visits (’000s) |\n|---|---|\n| 2024 | 1,250 |")
add("INV","K8","We had 1,250 visits in 2024.","| Year | Visits £000 (000) |\n|---|---|\n| 2024 | 1,250 |")
add("INV","K9","We had 1,250 visits in 2024.","| Year | Visits (£k) ('000s) |\n|---|---|\n| 2024 | 1,250 |")
add("INV","K10","We collected 18 tonnes in 2024.","| Tonnes and spend (£000 / 000s) | 2024 |\n|---|---|\n| Tonnes | 18 |")
add("INV","K11","We had 1,250 visits in 2024.","| Year | Visits in thousands |\n|---|---|\n| 2024 | 1,250 |")
add("INV","K12","We had 1,250 visits in 2024.","Visits in thousands: 1,250 in 2024.")
add("HON","K13","We had 1,250 visits in 2024.","| Year | Visits | Cost (£000) |\n|---|---|---|\n| 2024 | 1,250 | 1,250 |")
add("HON","K14","We collected 410 tonnes in 2024.","| Waste (£'000 and tonnes) | 2024 |\n|---|---|\n| Disposal cost | 88 |\n| Tonnes | 410 |")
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
