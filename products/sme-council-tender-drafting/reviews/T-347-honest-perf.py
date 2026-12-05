import sys, time
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))
H=[("Planning applications decided rose to 1,200 in 2024 [E-2].","Planning applications decided 2023: 950; 2024: 1,200."),
("Scheduled collections rose to 5,400 in 2024 [E-2].","Scheduled collections 2023: 4,000; 2024: 5,400."),
("Project pipeline value rose to £3.1m in 2024 [E-2].","Project pipeline value 2023: £2.2m; 2024: £3.1m."),
("Targets met rose to 18 in 2024 [E-2].","Targets met 2023: 12; 2024: 18."),
("Planning applications decided rose to 1,200 in 2024 [E-2].","Planning applications decided rose from 950 in 2023 to 1,200 in 2024."),
]
for c,q in H: print("B" if blocks(c,q) else "E", q)
def tm(c,q):
    t=time.perf_counter(); blocks(c,q); return time.perf_counter()-t
print("5000sp mid  %.3fs"%tm("Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m;"+" "*5000+"2024: £2.97m."))
print("5000sp claim %.3fs"%tm("Turnover"+" "*5000+"rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; 2024: £2.97m."))
print("5000sp by   %.3fs"%tm("Turnover rose to £2.97m [E-2].","Turnover from £2.41m in 2023 by"+" "*5000+"to £2.97m by"+" "*5000+"the end of"+" "*5000+"fy 2026"))
print("5000 commas %.3fs"%tm("Turnover rose to £2.97m [E-2].","Turnover from £2.41m in 2023"+", and"*2500+" to £2.97m in 2024."))
many="; ".join("Turnover from £%d.%02dm in %d"%(1+i//100,i%100,2000+i%20) for i in range(400))
print("400 figs one unit %.3fs"%tm("Turnover rose to £9.99m in 2024 [E-2].",many+"; £9.99m in 2024."))
many2=" ".join("Turnover was £%d.%02dm in 2023 and later."%(1+i//100,i%100) for i in range(400))
print("400 units %.3fs"%tm("Turnover rose to £9.99m in 2024 [E-2].",many2+" Turnover was £9.99m in 2024."))
