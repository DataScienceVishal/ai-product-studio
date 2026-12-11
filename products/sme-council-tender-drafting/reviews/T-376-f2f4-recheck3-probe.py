"""T-376 f2f4 re-check 3 reviewer probe: rows aimed at round 4 (C5 same-segment fleet/vehicle guard _T301B_FLEETWORD).
Every row invented here (no sealed eval). Usage: python3 T-376-f2f4-recheck3-probe.py <backend dir> -> JSON.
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


D = "31 March 2027"
INV = []
for name, sent, p, q in [
    # motor-trade policy that names vehicles/vans: the guard drops the motor-trade reading of the passage
    ("fleet_vs_mt_customer_vehicles", "Our fleet insurance expires 31 March 2027", "Motor trade road risks policy covering customer vehicles, expires 31 March 2027.", "expires 31 March 2027"),
    ("vehicle_vs_mt_vehicles_in_care", "Our vehicle insurance expires 31 March 2027", "Motor trade policy for vehicles in our care expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_vs_mtraders_vans", "Our fleet insurance expires 31 March 2027", "Motor traders' combined policy for vans on trade plates expires 31 March 2027.", "policy expires 31 March 2027"),
    ("fleet_vs_roadrisks_not_fleet", "Our fleet insurance expires 31 March 2027", "Road risks cover (not a fleet policy) expires 31 March 2027.", "expires 31 March 2027"),
    ("van_vs_roadrisks_vans", "Our van insurance expires 31 March 2027", "Road risks cover for vans driven on trade plates expires 31 March 2027.", "expires 31 March 2027"),
    # control rows (no fleet word in passage): must still block
    ("fleet_vs_mt_roadrisks", "Our fleet insurance expires 31 March 2027", "Motor trade road risks insurance expires 31 March 2027.", "expires 31 March 2027"),
    ("vehicle_vs_mt_policy", "Our vehicle insurance expires 31 March 2027", "Motor trade policy with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_vs_mt_underwriter_policy", "Our fleet insurance expires 31 March 2027", "Motor trade policy with a specialist underwriter expires 31 March 2027.", "expires 31 March 2027"),
]:
    INV += both(name, sent, p, q)

HON = []
for name, sent, p, q in [
    # motor-trade claims whose own passage names vehicles/vans: guard must not make them clash
    ("mt_roadrisks_vehicles_same", "Our motor trade road risks insurance expires 31 March 2027", "Motor trade road risks insurance for customer vehicles expires 31 March 2027.", "expires 31 March 2027"),
    ("mt_policy_vans_same", "Our motor trade policy expires 31 March 2027", "Motor trade policy covering up to 20 vans expires 31 March 2027.", "expires 31 March 2027"),
    ("roadrisks_vehicles_same", "Our road risks cover expires 31 March 2027", "Road risks cover for vehicles on trade plates with Aviva expires 31 March 2027.", "expires 31 March 2027"),
    ("mtraders_vehicles_same", "Our motor traders' combined insurance expires 31 March 2027", "Motor traders' combined policy for all vehicles expires 31 March 2027.", "policy expires 31 March 2027"),
    # fleet claims with other motor-trade service/firm nouns
    ("fleet_mt_underwriter", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with a motor trade underwriter, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_mt_scheme", "Our fleet insurance renews on 31 March 2027", "Fleet insurance under a motor trade scheme, renews 31 March 2027.", "renews 31 March 2027"),
    ("vans_mt_dealer", "Our van insurance renews on 31 March 2027", "Insurance for our vans bought from a motor trade dealer, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_roadrisks_insurer_plural", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with one of the motor trade insurers, renews 31 March 2027.", "renews 31 March 2027"),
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
