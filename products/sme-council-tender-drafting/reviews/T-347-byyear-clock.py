import sys, time as T
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))
H=[("Turnover rose to £2.97m [E-2].","Turnover: £2.41m in 2023; £2.97m by 2024."),
("Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; 2024: £2.97m (by 2024 year end)."),
("Turnover rose to £2.97m [E-2].","Turnover was £2.41m in 2023, compared with £2.97m by 2024."),
("Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; 2024: £2.97m, ahead of plan."),
("Turnover rose to £2.97m in 2024 [E-2].","Turnover 2023: £2.41m; 2024: £2.97m (2026 forecast: £3.5m)."),
("Our planning team grew to 15 in 2024 [E-2].","Planning team 2023: 12; 2024: 15."),
("Turnover rose to £2.97m in 2024 [E-2].","Turnover (£m) 2023: 2.41; 2024: 2.97."),
("Turnover rose to £2.97m in 2024 [E-2].","Revenue 2023: £2.41m; 2024: £2.97m."),
]
for c,q in H: print("B" if blocks(*(c,q)) else "E", q)
# clock: same text, fake years
q=("Turnover rose to £2.97m [E-2].","Turnover 2023: £2.41m; 2024: £2.97m by 2026 (2027 accounts).")
real=cc.time.gmtime
for yr in (2025,2026,2027,2030):
    cc.time.gmtime=lambda *a,yr=yr: T.struct_time((yr,6,1,0,0,0,0,152,0))
    sp="Turnover 2023: £2.41m; 2024: £2.97m by 2026 in the 2027 accounts"
    print("year",yr,"_t_future(span by 2026 w/ 2027)=",cc._t_future(sp,["£2.41m","£2.97m"]), "blocks:", blocks(*q))
cc.time.gmtime=real
