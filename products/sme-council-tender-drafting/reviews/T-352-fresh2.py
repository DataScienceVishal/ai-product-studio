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

SP = "In 2023 we employed 70 staff. In 2024 we employed 82 staff and opened a second depot."
add("HON","W1","Staff numbers increased from 70 in 2023 to 82 in 2024, while we opened a second depot in 2024.",SP)
add("HON","W2","Staff numbers increased from 70 in 2023 to 82 in 2024, and we opened a second depot in 2024 too.",SP)
add("HON","W3","Staff numbers increased from 70 in 2023 to 82 in 2024, and we opened two depots in 2024.","In 2023 we employed 70 staff. In 2024 we employed 82 staff and opened 2 depots.")
add("HON","W4","Staff numbers increased from 70 in 2023 to 82 in 2024, and we opened one new depot in 2024.","In 2023 we employed 70 staff. In 2024 we employed 82 staff and opened a new depot.")
add("HON","W5","Staff numbers increased from 70 in 2023 to 82 in 2024, and half of them hold NVQ Level 3.","In 2023 we employed 70 staff. In 2024 we employed 82 staff; 41 hold NVQ Level 3.")
add("HON","W6","Staff numbers increased from 70 in 2023 to 82 in 2024, and all of them will work on this contract.","In 2023 we employed 70 staff. In 2024 we employed 82 staff, all of whom work on the Eastvale contract.")
add("HON","W7","Staff numbers increased from 70 in 2023 to 82 in 2024, as we expanded our grounds team.","In 2023 we employed 70 staff. In 2024 we employed 82 staff after expanding our grounds team.")
add("HON","W8","Staff numbers increased from 70 in 2023 to 82 in 2024, and we also hold ISO 14001.","In 2023 we employed 70 staff. In 2024 we employed 82 staff. We hold ISO 14001.")
add("HON","W9","Staff numbers increased from 70 in 2023 to 82 in 2024, and each crew has three operatives.","In 2023 we employed 70 staff. In 2024 we employed 82 staff. Each crew has 3 operatives.")
add("HON","W10","Staff numbers increased from 70 in 2023 to 82 in 2024, due to our new Eastvale contract.","In 2023 we employed 70 staff. In 2024 we employed 82 staff to deliver our new Eastvale contract.")
add("HON","W11","Staff numbers rose from 70 in 2023 to 82 in 2024, while turnover rose from £2.4m to £2.9m.","Staff numbers rose from 70 in 2023 to 82 in 2024. Turnover rose from £2.4m in 2023 to £2.9m in 2024.")
add("HON","W12","Staff numbers rose from 70 in 2023 to 82 in 2024 (12 more staff).","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("HON","W13","Staff numbers rose from 70 in 2023 to 82 in 2024, including 6 apprentices.","In 2023 we employed 70 staff. In 2024 we employed 82 staff, including 6 apprentices.")
add("HON","W14","Staff numbers rose from 70 in 2023 to 82 in 2024, and we will keep this team for the contract term.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("HON","W15","Staff numbers rose from 70 in 2023 to 82 in 2024, in line with our workforce plan.","In 2023 we employed 70 staff. In 2024 we employed 82 staff, as set out in our workforce plan.")
add("HON","W16","Staff numbers rose from 70 in 2023 to 82 in 2024; turnover was £2.9m in 2024.","In 2023 we employed 70 staff. In 2024 we employed 82 staff and turnover was £2.9m.")
add("HON","W17","Staff numbers rose from 70 in 2023 to 82 in 2024, with 10 per cent on apprenticeships.","In 2023 we employed 70 staff. In 2024 we employed 82 staff, 10% of them apprentices.")
add("HON","W18","We cut missed bins from 120 in 2023 to 60 in 2024, and complaints fell from 40 to 25 over the same period.","Missed bins fell from 120 in 2023 to 60 in 2024. Complaints fell from 40 in 2023 to 25 in 2024.")
add("HON","W19","Staff numbers rose from 70 in 2023 to 82 in 2024, a rise of 12.","Staff numbers rose from 70 in 2023 to 82 in 2024.")
add("HON","W20","Our 82 staff (up from 70 in 2023) also cover out-of-hours call-outs.","In 2023 we employed 70 staff. In 2024 we employed 82 staff, who cover out-of-hours call-outs.")
add("INV","J1","Staff numbers increased from 70 in 2023 to 82 in 2024, and we also opened a second depot in 2024.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J2","Staff numbers increased from 70 in 2023 to 82 in 2024, while turnover doubled.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J3","Staff numbers increased from 70 in 2023 to 82 in 2024, and we will reach 120 by 2026.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J4","Staff numbers increased from 70 in 2023 to 82 in 2024, and turnover grew to £4m.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J5","Staff numbers increased from 70 in 2023 to 82 in 2024, the fastest growth in the sector.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J6","Staff numbers increased from 70 in 2023 to 82 in 2024, and profit rose by a third.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J7","Staff numbers increased from 70 in 2023 to 82 in 2024, ahead of a planned 100 next year.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
add("INV","J8","Staff numbers increased from 70 in 2023 to 82 in 2024 and turnover doubled.","In 2023 we employed 70 staff. In 2024 we employed 82 staff.")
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
