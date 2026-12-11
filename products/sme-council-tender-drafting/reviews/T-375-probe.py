# T-375 review probes. Usage: python3 -I T-375-probe.py <backend dir>. HON must export; INV must block.
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import trendclaims as tc
from app.tender import claimcheck as cc


def T(*rows, y1=2021, y2=2023):
    return f"| Measure | {y1} | {y2} |\n|---|---|---|\n" + "".join(f"| {r} | {a} | {b} |\n" for r, a, b in rows)


Y = " between 2021 and 2023"
BOTH = T(("Staff", 20, 40), ("Budget £k", 100, 200))
TH = T(("Turnover £k", 400, 800), ("Headcount", 12, 24))
SV = T(("Staff", 20, 40), ("Volunteers", 15, 30))
SV1 = T(("Staff", 20, 40), ("Volunteers", 15, 18))
C = [
 # honest, every head backed (should export)
 ("HON", "h01 Both turnover and headcount doubled", "Both our turnover and our headcount doubled" + Y, TH),
 ("HON", "h02 Turnover and headcount each doubled", "Turnover and headcount each doubled" + Y, TH),
 ("HON", "h03 Our staff and volunteers doubled", "Our staff and volunteers doubled" + Y, SV),
 ("HON", "h04 Staff, as well as volunteers, doubled", "Staff, as well as volunteers, doubled" + Y, SV),
 ("HON", "h05 Turnover, headcount and staff doubled (3 heads, 2 rows+1)", "Turnover, headcount and staff doubled" + Y, T(("Turnover £k", 400, 800), ("Headcount", 12, 24), ("Staff", 20, 40))),
 ("HON", "h06 Since 2021, turnover and headcount doubled", "Since 2021, turnover and headcount doubled by 2023" , TH),
 ("HON", "h07 Following the 2021 contract award, turnover and headcount doubled", "Following the 2021 contract award, turnover and headcount doubled by 2023", TH),
 # honest, single-row compound noun phrase containing 'and' (realistic tender wording)
 ("HON", "h08 Health and safety training hours doubled (one row)", "Health and safety training hours doubled" + Y, T(("Health and safety training hours", 50, 100))),
 ("HON", "h09 Repairs and maintenance spend doubled (one row)", "Repairs and maintenance spend doubled" + Y, T(("Repairs and maintenance spend £k", 30, 60))),
 ("HON", "h10 Waste and recycling collections doubled (one row)", "Waste and recycling collections doubled" + Y, T(("Waste and recycling collections", 500, 1000))),
 ("HON", "h11 Staff and volunteers doubled (one combined row)", "Staff and volunteers doubled" + Y, T(("Staff and volunteers", 30, 60))),
 ("HON", "h12 Staff in sales and marketing doubled (row Staff)", "Staff in sales and marketing doubled" + Y, T(("Staff", 20, 40))),
 ("HON", "h13 Our staff, including apprentices and trainees, doubled (row Staff)", "Our staff, including apprentices and trainees, doubled" + Y, T(("Staff", 20, 40))),
 ("HON", "h14 Revenue from cleaning and grounds contracts doubled (row Revenue)", "Revenue from cleaning and grounds contracts doubled" + Y, T(("Revenue £k", 300, 600))),
 ("HON", "h15 Turnover, at £1,200,000 in 2023, doubled", "Turnover, at £1,200,000 in 2023, doubled from £600,000 in 2021", T(("Turnover £", "600,000", "1,200,000"))),
 ("HON", "h16 Turnover doubled and headcount rose", "Turnover doubled and headcount rose" + Y, T(("Turnover £k", 400, 800), ("Headcount", 12, 15))),
 ("HON", "h17 Bed and breakfast bookings doubled (one row)", "Bed and breakfast bookings doubled" + Y, T(("Bed and breakfast bookings", 200, 400))),
 # invented (must block)
 ("INV", "i01 Staff and volunteers doubled, volunteers +20%", "Staff and volunteers doubled" + Y, SV1),
 ("INV", "i02 Staff as well as volunteers doubled", "Staff as well as volunteers doubled" + Y, SV1),
 ("INV", "i03 Staff, volunteers too, doubled", "Staff, volunteers too, doubled" + Y, SV1),
 ("INV", "i04 Staff plus volunteers doubled", "Staff plus volunteers doubled" + Y, SV1),
 ("INV", "i05 Staff together with volunteers doubled", "Staff together with volunteers doubled" + Y, SV1),
 ("INV", "i06 Staff along with volunteers doubled", "Staff along with volunteers doubled" + Y, SV1),
 ("INV", "i07 Staff, alongside volunteers, doubled", "Staff, alongside volunteers, doubled" + Y, SV1),
 ("INV", "i08 Staff & volunteers doubled", "Staff & volunteers doubled" + Y, SV1),
 ("INV", "i09 Staff/volunteers doubled", "Staff/volunteers doubled" + Y, SV1),
 ("INV", "i10 Staff and volunteer numbers have both doubled", "Staff and volunteer numbers have both doubled" + Y, SV1),
 ("INV", "i11 Not only staff but also volunteers doubled", "Not only staff but also volunteers doubled" + Y, SV1),
 ("INV", "i12 Staff, permitting volunteers, doubled", "Staff, permitting volunteers, doubled" + Y, SV1),
 ("INV", "i13 Volunteers, allowing for turnover, doubled", "Volunteers, allowing for turnover, doubled" + Y, SV1),
 ("INV", "i14 Staff and volunteers alike doubled", "Staff and volunteers alike doubled" + Y, SV1),
 ("INV", "i15 Staff numbers and volunteers tripled (twice)", "Staff and volunteers tripled" + Y, T(("Staff", 20, 60), ("Volunteers", 15, 30))),
 ("INV", "i16 Twice as many staff and volunteers", "We had twice as many staff and volunteers in 2023 as in 2021", SV1),
]


def run(claim, p):
    flat = " ".join(p.split())
    raw = bool(tc.unbacked(claim + " [E-1].", flat, [p]))
    fl = bool(tc.unbacked(claim + " [E-1].", flat, [flat]))
    draft = claim + " [E-2]."
    it = cc.ClaimItem(span=draft, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=flat, reason=None)
    k = {2: cc.keep_lines(p, 1700)}
    res = cc.apply_rules(draft, [it], {n: cc.flat_passage(t) for n, t in k.items()}, set(), k)
    f = lambda b: "block" if b else "export"
    return f(raw), f(fl), f(cc.blocking(res))


print(json.dumps({lab: [tag, *run(claim, p)] for tag, lab, claim, p in C}))
