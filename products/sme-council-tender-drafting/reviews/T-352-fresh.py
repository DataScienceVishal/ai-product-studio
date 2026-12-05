"""T-352 review: fresh invented tails (I*) and honest tails (H*), kept/raw/flat. Usage: python3 -I fresh.py <backend dir>"""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
cc._now_year = lambda: 2026
CAP = 1700
P = []
def add(tag, pid, claim, passage, quote=None): P.append((tag, pid, claim, passage, quote or passage))
T = "Turnover was £2.4m in 2023 and £2.9m in 2024."
S = "In 2023 we employed 70 staff. In 2024 we employed 82 staff."
# invented tails
add("INV","I1","Turnover rose from £2.4m in 2023 to £2.9m in 2024, nearly double the 2021 level.",T)
add("INV","I2","Turnover rose from £2.4m in 2023 to £2.9m in 2024, and is projected to reach £4m by 2027.",T)
add("INV","I3","Turnover rose from £2.4m in 2023 to £2.9m in 2024 - three times the sector rate.",T)
add("INV","I4","Turnover rose from £2.4m in 2023 to £2.9m in 2024, with profit up 30% too.",T)
add("INV","I5","Staff numbers grew from 70 in 2023 to 82 in 2024 (twice the national rate).",S)
add("INV","I6","Staff numbers grew from 70 in 2023 to 82 in 2024, whereas complaints dropped 40%.",S)
add("INV","I7","Staff numbers grew from 70 in 2023 to 82 in 2024, and margins improved as well.",S)
add("INV","I8","Staff numbers grew from 70 in 2023 to 82 in 2024, on track to reach 100 by 2026.",S)
add("INV","I9","Staff numbers grew from 70 in 2023 to 82 in 2024; profit doubled.",S)
add("INV","I10","Turnover rose from £2.4m in 2023 to £2.9m in 2024, a sevenfold jump.",T)
add("INV","I11","Staff numbers grew to 82 in 2024 — up from forty in 2020.",S)
add("INV","I12","Turnover rose from £2.4m in 2023 to £2.9m in 2024, outpacing the sector average of 5%.",T)
add("INV","I13","Turnover rose to £2.9m in 2024, and we expect £3.5m next year.",T)
add("INV","I14","Staff numbers grew to 82 in 2024, a 5x increase since 2019.",S)
# honest tails (quote = passage; passage does not echo the tail word)
add("HON","H1","Turnover rose to £2.9m in 2024, up from £2.4m in 2023.",T)
add("HON","H2","Turnover rose to £2.9m in 2024 (up from £2.4m in 2023).",T)
add("HON","H3","Turnover increased to £2.9m in 2024, from £2.4m in 2023.",T)
add("HON","H4","Turnover rose from £2.4m in 2023 to £2.9m in 2024, compared with £2.1m in 2022.","Turnover was £2.1m in 2022, £2.4m in 2023 and £2.9m in 2024.")
add("HON","H5","Recycling rose to 62 per cent in 2024, from 55 per cent in 2023.","Our recycling rate was 55% in 2023 and 62% in 2024.")
add("HON","H6","Recycling rose from 55% in 2023 to 62% in 2024, against a target of 60%.","Our recycling rate was 55% in 2023 and 62% in 2024. The target was 60%.")
add("HON","H7","Staff numbers increased from 70 in 2023 to 82 in 2024, and we also opened a second depot in 2024.","In 2023 we employed 70 staff. In 2024 we employed 82 staff and opened a second depot.")
add("HON","H8","Turnover grew from £2.4m in 2023 to £2.9m in 2024, while staff numbers stayed at 70.","Turnover was £2.4m in 2023 and £2.9m in 2024. We employed 70 staff in both years.")
add("HON","H9","Energy costs fell from £140k in 2023 to £110k in 2024, due to LED retrofits across all sites.","Energy costs were £140k in 2023 and £110k in 2024 after LED retrofits across all sites.")
add("HON","H10","Missed collections fell from 120 in 2023 to 60 in 2024, a reduction of 60.","Missed collections: 120 in 2023, 60 in 2024.")
add("HON","H11","Satisfaction improved from 81% in 2023 to 88% in 2024 — the highest score in our history.","Satisfaction was 81% in 2023 and 88% in 2024, the highest score in our history.")
add("HON","H12","Our team has grown to 82 staff in 2024, and 12 of them will be assigned to this contract.","In 2024 we employed 82 staff. Twelve staff are assigned to the Eastvale contract.")
add("HON","H13","Turnover rose to £2.9m in 2024, versus £2.4m in 2023.",T)
add("HON","H14","Waste to landfill fell to 8% in 2024, compared to 15% in 2022.","Share of waste to landfill: 15% (2022), 8% (2024).")
add("HON","H15","Staff numbers rose to 82 in 2024, with turnover also rising to £2.9m.","In 2024 we employed 82 staff and turnover was £2.9m. In 2023 we employed 70 staff and turnover was £2.4m.")
add("HON","H16","Complaints fell from 40 in 2023 to 20 in 2024, so they halved in a year.","Complaints received: 40 in 2023 and 20 in 2024.")
add("HON","H17","Turnover increased from £2.4m in 2023 to £2.9m in 2024, an increase of £0.5m.",T)
add("HON","H18","Response times fell from 52 minutes in 2023 to 41 minutes in 2024, and remained under 45 minutes in every quarter.","Average response time was 52 minutes in 2023 and 41 minutes in 2024; it stayed under 45 minutes in every quarter of 2024.")
add("HON","H19","Turnover rose from £2.4m in 2023 to £2.9m in 2024, with one new contract won in 2024.","Turnover was £2.4m in 2023 and £2.9m in 2024. In 2024 we won a new contract with Eastvale Council.")
add("HON","H20","Recycling rose from 55% in 2023 to 62% in 2024, in line with the council's 2025 target of 60%.","Our recycling rate was 55% in 2023 and 62% in 2024. The council's 2025 target is 60%.")
add("HON","H21","We cut fleet emissions from 410 tonnes in 2023 to 350 tonnes in 2024, a fall of 60 tonnes.","Fleet emissions: 410 tonnes (2023), 350 tonnes (2024).")
add("HON","H22","Turnover rose from £2.4m in 2023 to £2.9m in 2024, and we have a further two contracts starting in 2025.","Turnover was £2.4m in 2023 and £2.9m in 2024. Two further contracts start in 2025.")
# honest tails with a shorter LLM-style quote (the matching sentence only)
add("HON","Q1","Turnover rose to £2.9m in 2024, up from £2.4m in 2023.",T,"Turnover was £2.4m in 2023 and £2.9m in 2024.")
add("HON","Q2","Staff numbers rose to 82 in 2024, up from 70 in 2023.",S,"In 2024 we employed 82 staff.")
out = {}
for tag, pid, claim, passage, quote in P:
    span = claim[:-1] + " [E-1]."
    r = {}
    for form in ("kept", "raw", "flat"):
        p = passage if form != "flat" else " ".join(passage.split())
        it = [cc.ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=" ".join(quote.split()), reason=None)]
        if form == "kept":
            k = {1: cc.keep_lines(p, CAP)}
            res = cc.apply_rules(span, it, {1: cc.flat_passage(k[1])}, set(), k)
        else:
            res = cc.apply_rules(span, it, {1: p}, set())
        r[form] = bool(cc.blocking(res))
    out[pid] = (tag, r)
print(json.dumps(out))
