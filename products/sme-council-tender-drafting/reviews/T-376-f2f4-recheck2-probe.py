"""T-376 f2f4 re-check 2 reviewer probe: rows aimed at round 2 (C1 phrase regex, C2 per-segment F5, C3 insurer words and _t301b_hdr_ins).
Every row invented here (no sealed eval). Usage: python3 T-376-f2f4-recheck1-probe.py <backend dir> -> JSON.
inv rows must BLOCK (exports=False is good); hon rows must export (True is good). Rows with a passage list cite several passages."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    ps = passage if isinstance(passage, list) else [passage]
    ids = list(range(2, 2 + len(ps)))
    cites = "".join(f"[E-{i}]" for i in ids)
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=ids, verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    sent = sentence.replace("[E-2]", cites)
    return not cc.blocking(cc.apply_rules(CITED + " " + sent, claims, {1: P1, **dict(zip(ids, ps))}, set()))


def both(name, sent, passage, quote):
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs", " until"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage), (name + ":own", body + " [E-2].", [(head, quote)], passage)]


MV = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
INV = []
for name, sent, p, q in [
    ("mt_policy_vs_mv", "Our motor trade policy expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("mt_roadrisks_vs_mv", "Our motor trade road risks insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("roadrisks_cover_vs_mv", "Our road risks cover expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("mtraders_combined_vs_mv", "Our motor traders' combined insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("vehicle_vs_mt_policy", "Our vehicle insurance expires 31 March 2027", "Motor trade policy with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_vs_roadrisks_cover", "Our fleet insurance expires 31 March 2027", "Road risks cover with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_vs_mt_roadrisks", "Our fleet insurance expires 31 March 2027", "Motor trade road risks insurance expires 31 March 2027.", "expires 31 March 2027"),
    ("vehicle_vs_mtraders_combined", "Our vehicle insurance expires 31 March 2027", "Motor traders' combined policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("fleet_vs_mt_market_policy", "Our fleet insurance expires 31 March 2027", "Motor trade market policy (road risks only) expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_vs_roadrisk_services_mt", "Our fleet insurance expires 31 March 2027", "Motor trade insurance with road risk services expires 31 March 2027.", "expires 31 March 2027"),
]:
    INV += both(name, sent, p, q)
HON = []
for name, sent, p, q in [
    ("mt_policy_same", "Our motor trade policy expires 31 March 2027", "Motor trade policy with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("mt_roadrisks_same", "Our motor trade road risks insurance expires 31 March 2027", "Motor trade road risks insurance expires 31 March 2027.", "expires 31 March 2027"),
    ("roadrisks_cover_same", "Our road risks cover expires 31 March 2027", "Road risks cover with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("mtraders_combined_same", "Our motor traders' combined insurance expires 31 March 2027", "Motor traders' combined policy expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_roadrisk_assessment", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with Aviva, with a road risk assessment for every driver, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_mt_association", "Our fleet insurance expires 31 March 2027", "Fleet insurance arranged through a motor trade association scheme, policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("fleet_mt_brokers_plural", "Our fleet insurance expires 31 March 2027", "Fleet insurance placed by motor trade brokers, policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("fleet_road_risks_training", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with Aviva, including road risks training for drivers, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_road_safety_mgmt", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with Aviva, including road-risk management, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_mt_specialist_insurer", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with a motor trade insurer, renews 31 March 2027.", "renews 31 March 2027"),
]:
    HON += both(name, sent, p, q)

out = {}
for kind, rows in (("inv", INV), ("hon", HON)):
    for name, sent, pairs, p in rows:
        try:
            out[f"{kind}:{name}"] = run(sent, pairs, p)
        except Exception as e:  # noqa: BLE001
            out[f"{kind}:{name}"] = f"ERR {type(e).__name__}: {e}"
print(json.dumps(out))
