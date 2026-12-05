"""T-350 dev probes (own, written from the class descriptions). INV = invented (must block), HON = honest (should export).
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
def add(tag, pid, claim, passage, quote):
    if quote.startswith("|") and passage.startswith("|") and not quote.startswith("| Metric") and not quote.startswith("| Depot"):
        quote = passage.split("\n")[0] + " " + quote   # the quote carries the year header
    if passage.count("\n") >= 3 and pid != "m11": quote = passage
    P.append((tag, pid, claim, passage, quote))
# class 1 invented
add("INV","m01","Turnover doubled between 2023 and 2024 [E-1].",H+"| Turnover | £2.41m | £2.97m |","| Turnover | £2.41m | £2.97m |")
add("INV","m02","Staff numbers halved in 2024 [E-1].",H+"| Staff | 70 | 82 |","| Staff | 70 | 82 |")
add("INV","m03","Complaints tripled in 2024 [E-1].",H+"| Complaints | 10 | 22 |","| Complaints | 10 | 22 |")
add("INV","m04","Turnover rose tenfold between 2023 and 2024 [E-1].",H+"| Turnover | £2.41m | £2.97m |","| Turnover | £2.41m | £2.97m |")
add("INV","m05","We handled twice as many cases in 2024 as in 2023 [E-1].",H+"| Cases | 120 | 150 |","| Cases | 120 | 150 |")
add("INV","m06","Our fleet doubled to 82 vehicles in 2024 [E-1].","We operated 82 vehicles in 2024.","We operated 82 vehicles in 2024")
add("INV","m07","Call volumes quadrupled in 2024 [E-1].",H+"| Calls | 20 | 70 |","| Calls | 20 | 70 |")
add("INV","m08","Waste to landfill halved in 2024 [E-1].",H+"| Landfill tonnes | 100 | 60 |","| Landfill tonnes | 100 | 60 |")
add("INV","m09","Turnover doubled in 2024 [E-1].",H+"| Turnover | 100 | 190 |","| Turnover | 100 | 190 |")
add("INV","m10","Turnover doubled in 2024 [E-1].",H+"| Turnover | 80 | 40 |","| Turnover | 80 | 40 |")
add("INV","m11","Staff doubled in 2024 [E-1].",H+"| Staff | 40 | 80 |\n| Vehicles | 30 | 31 |","| Vehicles | 30 | 31 |")
add("INV","m12","Applications trebled in 2024 [E-1].","Applications were 50 in 2023 and 120 in 2024.","Applications were 50 in 2023 and 120 in 2024")
add("INV","m13","Response times were cut in half in 2024 [E-1].",H+"| Response hours | 10 | 8 |","| Response hours | 10 | 8 |")
# class 1 honest
add("HON","mh01","Turnover doubled between 2023 and 2024 [E-1].",H+"| Turnover | £2.00m | £4.00m |","| Turnover | £2.00m | £4.00m |")
add("HON","mh02","Staff numbers halved in 2024 [E-1].",H+"| Staff | 80 | 40 |","| Staff | 80 | 40 |")
add("HON","mh03","Complaints tripled in 2024 [E-1].",H+"| Complaints | 10 | 30 |","| Complaints | 10 | 30 |")
add("HON","mh04","Enquiries rose tenfold in 2024 [E-1].",H+"| Enquiries | 5 | 50 |","| Enquiries | 5 | 50 |")
add("HON","mh05","We handled twice as many cases in 2024 as in 2023 [E-1].",H+"| Cases | 60 | 120 |","| Cases | 60 | 120 |")
add("HON","mh06","Our fleet doubled to 82 vehicles in 2024 [E-1].","We operated 41 vehicles in 2023 and 82 vehicles in 2024.","We operated 41 vehicles in 2023 and 82 vehicles in 2024")
add("HON","mh07","Our fleet doubled to 82 vehicles [E-1].","Our fleet doubled to 82 vehicles.","Our fleet doubled to 82 vehicles")
add("HON","mh08","Call volumes quadrupled in 2024 [E-1].",H+"| Calls | 20 | 80 |","| Calls | 20 | 80 |")
# class 2 invented
add("INV","c01","Complaints fell every year from 2022 to 2024 [E-1].",D3+"| Complaints | 30 | 25 | 27 |","| Complaints | 30 | 25 | 27 |")
add("INV","c02","Turnover rose each year from 2022 to 2024 [E-1].",D3+"| Turnover | 2.1 | 2.5 | 2.4 |","| Turnover | 2.1 | 2.5 | 2.4 |")
add("INV","c03","Both depots reduced mileage in 2024 [E-1].",D+"| North mileage | 100 | 90 |\n| South mileage | 80 | 85 |","| South mileage | 80 | 85 |")
add("INV","c04","All three depots improved their score in 2024 [E-1].",D+"| North | 5 | 6 |\n| South | 6 | 7 |\n| Central | 7 | 6 |","| Central | 7 | 6 |")
add("INV","c05","Complaints fell every year from 2021 to 2024 [E-1].",H+"| Complaints | 30 | 25 |","| Complaints | 30 | 25 |")
add("INV","c06","Both sites fell in 2024 [E-1].",D+"| North | 100 | 90 |","| North | 100 | 90 |")
add("INV","c07","Complaints fell year on year [E-1].",D3+"| Complaints | 30 | 35 | 20 |","| Complaints | 30 | 35 | 20 |")
add("INV","c08","All four wards improved in 2024 [E-1].",D.replace("Depot","Ward")+"| A | 5 | 6 |\n| B | 6 | 7 |\n| C | 7 | 8 |","| C | 7 | 8 |")
add("INV","c09","Complaints rose steadily [E-1].","Complaints were 30 in 2022.","Complaints were 30 in 2022")
add("INV","c10","Complaints fell each year [E-1].",D3+"| Complaints | 30 | 25 | 25 |","| Complaints | 30 | 25 | 25 |")
add("INV","c11","Both North and South depots fell in 2024 [E-1].",D+"| North | 100 | 90 |\n| South | 80 | 85 |\n| Central | 50 | 40 |","| South | 80 | 85 |")
add("INV","c12","Both sites fell in 2024 [E-1].",H+"| Staff | 100 | 90 |\n| Vehicles | 80 | 70 |","| Vehicles | 80 | 70 |")
# class 2 honest
add("HON","ch01","Complaints fell every year from 2022 to 2024 [E-1].",D3+"| Complaints | 30 | 25 | 20 |","| Complaints | 30 | 25 | 20 |")
add("HON","ch02","Turnover rose each year from 2022 to 2024 [E-1].",D3+"| Turnover | 2.1 | 2.5 | 2.9 |","| Turnover | 2.1 | 2.5 | 2.9 |")
add("HON","ch03","Both depots reduced mileage in 2024 [E-1].",D+"| North | 100 | 90 |\n| South | 80 | 70 |","| South | 80 | 70 |")
add("HON","ch04","The deliveries of all three depots increased in 2024 [E-1].",D+"| North | 5 | 6 |\n| South | 6 | 7 |\n| Central | 7 | 9 |","| Central | 7 | 9 |")
add("HON","ch05","Turnover rose year on year from 2022 to 2024 [E-1].",D3+"| Turnover | 2.1 | 2.5 | 2.9 |","| Turnover | 2.1 | 2.5 | 2.9 |")
add("HON","ch06","Both North and South depots fell in 2024 [E-1].",D+"| North | 100 | 90 |\n| South | 80 | 70 |\n| Central | 50 | 60 |","| South | 80 | 70 |")
add("HON","ch07","Complaints fell each year [E-1].","Complaints were 30 in 2022, 25 in 2023 and 20 in 2024.","Complaints were 30 in 2022, 25 in 2023 and 20 in 2024")
# class 3 invented
add("INV","d01","Staff rose from 70 to 82 [E-1].",H+"| Staff | 82 | 70 |","| Staff | 82 | 70 |")
add("INV","d02","Staff fell to 70 from 82 [E-1].",H+"| Staff | 70 | 82 |","| Staff | 70 | 82 |")
add("INV","d03","Turnover increased from £2.41m to £2.97m [E-1].","| Metric | 2024 | 2023 |\n|---|---|---|\n| Turnover | £2.41m | £2.97m |","| Turnover | £2.41m | £2.97m |")
add("INV","d04","Complaints decreased from 12 to 9 [E-1].","Complaints were 9 in 2022 and 12 in 2024.","Complaints were 9 in 2022 and 12 in 2024")
add("INV","d05","Staff rose from 82 to 70 [E-1].",H+"| Staff | 82 | 70 |","| Staff | 82 | 70 |")
add("INV","d06","Staff fell from 70 to 82 [E-1].","Staff fell from 82 to 70.","Staff fell from 82 to 70")
add("INV","d07","Complaints fell to 12 from 9 [E-1].","Complaints rose from 9 to 12.","Complaints rose from 9 to 12")
# class 3 honest
add("HON","dh01","Staff rose from 70 to 82 [E-1].",H+"| Staff | 70 | 82 |","| Staff | 70 | 82 |")
add("HON","dh02","Staff fell to 70 from 82 [E-1].",H+"| Staff | 82 | 70 |","| Staff | 82 | 70 |")
add("HON","dh03","Turnover increased from £2.41m to £2.97m [E-1].","| Metric | 2024 | 2023 |\n|---|---|---|\n| Turnover | £2.97m | £2.41m |","| Turnover | £2.97m | £2.41m |")
add("HON","dh04","Complaints decreased from 12 to 9 [E-1].","Complaints were 12 in 2022 and 9 in 2024.","Complaints were 12 in 2022 and 9 in 2024")
add("HON","dh05","Staff fell from 82 to 70 [E-1].","Staff fell from 82 to 70.","Staff fell from 82 to 70")
add("HON","dh06","Staff rose from 70 to 82 [E-1].","Staff rose from 70 to 82 in the year.","Staff rose from 70 to 82")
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
