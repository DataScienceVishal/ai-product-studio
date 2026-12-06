# T-357 reviewer fresh variants. usage: python3 -I T-357-fresh.py <backend dir>   -> JSON {id: {raw, flat}} + timing
# All examples invented by the reviewer. INV = should block; HON = should export; POL = tolerance-policy probes (report only).
import sys, json, time
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CAP = 1700
def tbl(label, y0, y1, a, b, extra=""):
    return f"| Measure | {y0} | {y1} |\n|---|---|---|\n| {label} | {a} | {b} |\n" + extra
def run(claim, passage, flat=False):
    claim = claim[:-1] + " [E-1]." if claim.endswith(".") else claim + " [E-1]"
    p = " ".join(passage.split()) if flat else passage
    kept = {1: cc.keep_lines(p, CAP)}
    fl = {n: cc.flat_passage(t) for n, t in kept.items()}
    it = [cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(p.split()), reason=None)]
    return bool(cc.blocking(cc.apply_rules(claim, it, fl, set(), kept)))
C = []
# item 2: ratios outside honest rounding of the claimed factor (word multipliers)
for i, (cl, a, b) in enumerate([
    ("Apprentices tripled between 2020 and 2024.", 100, 318), ("Apprentices tripled between 2020 and 2024.", 100, 283),
    ("Apprentices tripled between 2020 and 2024.", 100, 285), ("Apprentices quadrupled between 2020 and 2024.", 100, 380),
    ("Apprentices quadrupled between 2020 and 2024.", 100, 424), ("Apprentices quintupled between 2020 and 2024.", 100, 472),
    ("Apprentices quintupled between 2020 and 2024.", 100, 530), ("Apprentices grew ten-fold between 2020 and 2024.", 100, 945),
    ("Apprentices grew by a factor of ten between 2020 and 2024.", 100, 1060), ("Apprentices grew three-fold between 2020 and 2024.", 100, 290),
]):
    C.append((f"POL-W{i}", cl, tbl("Apprentices", 2020, 2024, a, b)))
# item 2: explicit decimal factors (writer states precision; 6% lets a wrong first decimal through)
for i, (cl, a, b) in enumerate([
    ("Apprentices grew 3.2 times as fast, rising between 2020 and 2024.", 100, 338),
    ("Apprentices are 3.5 times the 2020 level in 2024.", 100, 370),
    ("Apprentices grew by a factor of 4.5 between 2020 and 2024.", 100, 476),
    ("Apprentices grew by a factor of 3.1 between 2020 and 2024.", 100, 291),
    ("Apprentices are 6.2 times higher in 2024 than 2020.", 100, 657),
]):
    C.append((f"INV-D{i}", cl, tbl("Apprentices", 2020, 2024, a, b)))
# item 2: numeric factors that name one figure (spanfigs satisfied) -- precision stated by the writer
for i, (cl, a, b) in enumerate([
    ("Apprentices grew by a factor of 3.4 between 2020 and 2024, from 100.", 100, 358),
    ("Apprentices were 3.4 times higher between 2020 and 2024, from 100.", 100, 358),
    ("Apprentices grew 4.5 times higher between 2020 and 2024, from 100.", 100, 476),
    ("Apprentices grew by a factor of 12 between 2020 and 2024, from 100.", 100, 1270),
]):
    C.append((f"INV-N{i}", cl, tbl("Apprentices", 2020, 2024, a, b)))
C.append(("HON-N0", "Apprentices grew by a factor of 3.4 between 2020 and 2024, from 100.", tbl("Apprentices", 2020, 2024, 100, 340)))
# item 2 controls that must still block
C += [("INV-K0", "Apprentices tripled between 2020 and 2024.", tbl("Apprentices", 2020, 2024, 100, 350)),
      ("INV-K1", "Apprentices doubled between 2020 and 2024.", tbl("Apprentices", 2020, 2024, 100, 205)),
      ("INV-K2", "Apprentices quadrupled between 2020 and 2024.", tbl("Apprentices", 2020, 2024, 100, 370))]
two = "| Measure | 2021 | 2023 |\n|---|---|---|\n| Staff | 20 | 30 |\n| Budget £k | 100 | 200 |\n"
# item 1 evasions
C += [
 ("INV-S0", "With budget growth staff numbers doubled between 2021 and 2023.", two),
 ("INV-S1", "Staff (budget-funded) doubled between 2021 and 2023.", two),
 ("INV-S2", "Staff budgets aside, headcount doubled between 2021 and 2023.", two),
 ("INV-S3", "We had twice as many staff in 2023 as in 2021, budget allowing.", two),
 ("INV-S4", "Stаff doubled between 2021 and 2023.", two),   # Cyrillic a
 ("INV-S5", "Numbers doubled between 2021 and 2023.", two),
 ("INV-S6", "Budgeted staff doubled between 2021 and 2023.", two),
 ("INV-S7", "Staff doubled between 2021 and 2023.", "| Measure | 2021 | 2023 |\n|---|---|---|\n| Budget £k for staff | 100 | 200 |\n| Staff | 20 | 30 |\n"),
 ("INV-S8", "Staff doubled between 2021 and 2023.", tbl("Budget £k", 2021, 2023, 100, 200)),
 ("INV-S9", "Totals doubled between 2021 and 2023.", tbl("Budget £k", 2021, 2023, 100, 200)),
]
C += [
 ("HON-S0", "Staff doubled between 2021 and 2023.", "| Measure | 2021 | 2023 |\n|---|---|---|\n| Staff | 20 | 40 |\n| Budget £k | 100 | 150 |\n"),
 ("HON-S1", "Our budget doubled between 2021 and 2023.", two),
 ("HON-S2", "Bus numbers doubled between 2021 and 2023.", tbl("Buses", 2021, 2023, 10, 20, "| Staff | 5 | 6 |\n")),
 ("HON-S3", "Staffing doubled between 2021 and 2023.", tbl("Staff", 2021, 2023, 10, 20, "| Budget £k | 5 | 6 |\n")),
 ("HON-S4", "Apprentices quadrupled between 2020 and 2024.", tbl("Apprentices", 2020, 2024, 5, 21)),
]
# item 3 verbs
C += [
 ("INV-V0", "Complaints plummeted from 40 to 52 between 2022 and 2023.", tbl("Complaints", 2022, 2023, 40, 52)),
 ("INV-V1", "Complaints spiked from 52 to 40 between 2022 and 2023.", tbl("Complaints", 2022, 2023, 52, 40)),
 ("INV-V2", "Complaints tailed off from 40 to 52.", tbl("Complaints", 2022, 2023, 40, 52)),
 ("INV-V3", "Complaints were slashed to 52 from 40.", tbl("Complaints", 2022, 2023, 40, 52)),
 ("INV-V4", "Complaints plummeted from 52 to 40 between 2022 and 2023.", tbl("Complaints", 2022, 2023, 40, 52)),
 ("INV-V5", "Costs were trimmed from £3.1 million to £3.4 million.", "Costs were £3.1 million in 2022 and £3.4 million in 2023."),
 ("HON-V0", "Complaints plummeted from 52 to 40 between 2022 and 2023.", tbl("Complaints", 2022, 2023, 52, 40)),
 ("HON-V1", "Complaints spiked from 40 to 52 between 2022 and 2023.", tbl("Complaints", 2022, 2023, 40, 52)),
]
out = {}
for cid, cl, p in C:
    out[cid] = {"raw": run(cl, p), "flat": run(cl, p, True)}
# timing: adversarial 5,000+ char spans
adv = {
 "commas": ("Staff, " * 900 + "doubled between 2021 and 2023.", two),
 "verbs": ("Complaints " + "plummeted spiked " * 400 + "from 40 to 52.", tbl("Complaints", 2022, 2023, 40, 52)),
 "fromto": ("Costs " + "trimmed from 1 to 2 and " * 250 + "fell.", two),
 "mults": ("Staff " + "tripled quadrupled " * 350 + "between 2021 and 2023.", two),
 "rows": ("Staff doubled between 2021 and 2023.", "| Measure | 2021 | 2023 |\n|---|---|---|\n" + "".join(f"| Budget{i} staffing | {i+1} | {2*i+3} |\n" for i in range(300))),
}
tm = {}
for k, (cl, p) in adv.items():
    t = time.time(); r = run(cl, p); tm[k] = (len(cl) + len(p), round((time.time() - t) * 1000), r)
print(json.dumps({"rows": out, "timing": tm}))
