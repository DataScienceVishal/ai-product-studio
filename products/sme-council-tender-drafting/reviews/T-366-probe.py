import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc
def T(row, a, b, y1=2019, y2=2023): return f"| Measure | {y1} | {y2} |\n|---|---|---|\n| {row} | {a} | {b} |\n"
C = [
 ("INV","v01 factor 3.4 over 3.55x","Repairs rose by a factor of 3.4, from 200 in 2019 to 710 in 2023", T("Repairs",200,710)),
 ("INV","v02 factor 2.5 over 2.6x","Visits rose by a factor of 2.5, from 400 in 2019 to 1040 in 2023", T("Visits",400,1040)),
 ("INV","v03 6.5 times as high over 6.85x","Bookings were 6.5 times as high at 1370 in 2023 as at 200 in 2019", T("Bookings",200,1370)),
 ("INV","v04 factor 4.5 over 4.7x","Enquiries rose by a factor of 4.5, from 50 in 2019 to 235 in 2023", T("Enquiries",50,235)),
 ("INV","v05 factor 7.25 over 7.6x","Users grew by a factor of 7.25, from 40 in 2019 to 304 in 2023", T("Users",40,304)),
 ("INV","v06 factor 3.0 over 3.5x","Repairs rose by a factor of 3.0, from 200 in 2019 to 700 in 2023", T("Repairs",200,700)),
 ("INV","v07 tripled over 3.5x","Repairs tripled from 200 in 2019 to 700 in 2023", T("Repairs",200,700)),
 ("INV","v08 factor 4 over 4.5x","Visits rose by a factor of 4, from 100 in 2019 to 450 in 2023", T("Visits",100,450)),
 ("INV","v09 factor 12 over 12.6x","Users rose by a factor of 12, from 10 in 2019 to 126 in 2023", T("Users",10,126)),
 ("INV","v10 3.2x more over 3.35x","Calls were 3.2 times higher at 335 in 2023 than 100 in 2019", T("Calls",100,335)),
 ("INV","v11 factor 9.9 over 10.4x","Tickets rose by a factor of 9.9, from 10 in 2019 to 104 in 2023", T("Tickets",10,104)),
 ("INV","v12 factor 3.4 wrong row","Repairs rose by a factor of 3.4, from 200 in 2019 to 680 in 2023", T("Visits",200,680)),
 ("HON","h01 factor 3.4 exact","Repairs rose by a factor of 3.4, from 200 in 2019 to 680 in 2023", T("Repairs",200,680)),
 ("HON","h02 factor 2.5 exact","Visits rose by a factor of 2.5, from 400 in 2019 to 1000 in 2023", T("Visits",400,1000)),
 ("HON","h03 factor 3.4 at 3.45x (1.5%)","Repairs rose by a factor of 3.4, from 200 in 2019 to 690 in 2023", T("Repairs",200,690)),
 ("HON","h04 quadrupled 4.2x","Visits quadrupled from 100 in 2019 to 420 in 2023", T("Visits",100,420)),
 ("HON","h05 factor 4 at 4.2x","Visits rose by a factor of 4, from 100 in 2019 to 420 in 2023", T("Visits",100,420)),
 ("HON","h06 five times as high 5.2x","Bookings were five times as high at 1040 in 2023 as at 200 in 2019", T("Bookings",200,1040)),
 ("HON","h07 6.5 times exact","Bookings were 6.5 times as high at 1300 in 2023 as at 200 in 2019", T("Bookings",200,1300)),
 ("HON","h08 factor 4.0 at 4.2x","Visits rose by a factor of 4.0, from 100 in 2019 to 420 in 2023", T("Visits",100,420)),
 ("HON","h09 tenfold 10.4x","Tickets rose tenfold from 10 in 2019 to 104 in 2023", T("Tickets",10,104)),
 ("HON","h10 doubled 2.03x","Calls doubled from 100 in 2019 to 203 in 2023", T("Calls",100,203)),
]
out = {}
for tag, lab, claim, p in C:
    u = bool(tc.unbacked(claim + " [E-1].", " ".join(p.split()), [p]))
    draft = claim + " [E-2]."
    it = cc.ClaimItem(span=draft, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=" ".join(p.split()), reason=None)
    k = {2: cc.keep_lines(p, 1700)}
    res = cc.apply_rules(draft, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)
    out[lab] = (tag, "block" if u else "export", "block" if cc.blocking(res) else "export")
print(json.dumps(out))
