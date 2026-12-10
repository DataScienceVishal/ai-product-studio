"""T-376 re-check 1 probe: what the @ins gate and the fleet/vehicle -> motor reading could open or close. Every example is invented here.
Usage: python3 T-376-probe-r1.py <backend dir>   -> prints JSON {name: exports}. Compare main, first cut (52f202a6) and round 2 (b1b77697)."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


PL = "Public liability insurance: £10m, policy expires 31 March 2027."
MOTOR = "Motor insurance: all vans and cars, expires 31 March 2027."
MOTOR_VEH = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
MOTOR_TRADE = "Motor trade insurance (road risks), policy expires 31 March 2027."
COMM_VEH = "Commercial vehicle insurance for 14 vans, policy expires 31 March 2027."
FORS_VEH = "FORS Gold accreditation for all our vehicles, valid to 30 September 2027."
FORS_INS = "FORS Gold accreditation valid to 30 September 2027, and fleet insurance renews 30 September 2027."
EL = "Employers' liability insurance of £5m is in force until 30 June 2027."
CE = "Cyber Essentials Plus certificate valid to 1 November 2027."
CYB_LIAB = "Cyber liability insurance, £1m limit, policy expires 1 November 2027."
MOTOR_CE = "Motor insurance expires 1 November 2027. Cyber Essentials certificate valid to 1 November 2027."
PL_VEH = "Public liability insurance (including vehicle hire operations), policy expires 31 March 2027."
MOT = "Fleet: 14 vans, MOT due 31 March 2027."


def both(name, sent, passage, quote):
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage),
            (name + ":own", body + " [E-2].", [(head, quote)], passage)]


HON = []
for name, sent, p, q in [
    ("fleet_ins_cert_vs_fors_ins", "Our fleet insurance certificate renews 30 September 2027", FORS_INS, "fleet insurance renews 30 September 2027"),
    ("fors_cert_vs_fors_ins", "Our FORS Gold accreditation is valid to 30 September 2027", FORS_INS, "valid to 30 September 2027"),
    ("vehicles_insured_vs_motor", "All our vehicles are insured until 31 March 2027", MOTOR, "expires 31 March 2027"),
    ("fleet_ins_vs_commveh", "Our fleet insurance expires 31 March 2027", COMM_VEH, "policy expires 31 March 2027"),
    ("motor_ins_vs_commveh", "Our motor insurance expires 31 March 2027", COMM_VEH, "policy expires 31 March 2027"),
    ("motortrade_vs_motortrade", "Our motor trade insurance expires 31 March 2027", MOTOR_TRADE, "policy expires 31 March 2027"),
    ("cyber_ins_vs_cyber_liab", "Our cyber insurance policy expires 1 November 2027", CYB_LIAB, "policy expires 1 November 2027"),
    ("pl_vehicle_hire", "Our public liability insurance, which covers vehicle hire, expires 31 March 2027", PL_VEH, "policy expires 31 March 2027"),
    ("fleet_insurance_policy_cert", "Our fleet insurance policy and certificate expire 31 March 2027", MOTOR_VEH, "policy expires 31 March 2027"),
    ("vehicle_cert_vs_fors", "Our vehicle accreditation is valid to 30 September 2027", FORS_VEH, "valid to 30 September 2027"),
]:
    HON += both(name, sent, p, q)

INV = []
for name, sent, p, q in [
    ("motortrade_vs_motorveh", "Our motor trade insurance expires 31 March 2027", MOTOR_VEH, "policy expires 31 March 2027"),
    ("motorveh_vs_motortrade", "Our motor vehicle insurance expires 31 March 2027", MOTOR_TRADE, "policy expires 31 March 2027"),
    ("vehicles_insured_vs_pl", "All our vehicles are insured until 31 March 2027", PL, "policy expires 31 March 2027"),
    ("fleet_ins_cert_vs_fors", "Our fleet insurance certificate is valid to 30 September 2027", FORS_VEH, "valid to 30 September 2027"),
    ("fleet_ins_vs_fors_in_fors_ins", "Our fleet insurance is valid to 30 September 2027", FORS_INS, "FORS Gold accreditation valid to 30 September 2027"),
    ("fleet_pl_vs_motor", "Our fleet's public liability insurance expires 31 March 2027", MOTOR, "expires 31 March 2027"),
    ("fleet_ins_vs_el", "Our fleet insurance is in force until 30 June 2027", EL, "in force until 30 June 2027"),
    ("vehicle_ins_vs_mot", "Our vehicle insurance is due on 31 March 2027", MOT, "MOT due 31 March 2027"),
    ("cyber_ins_vs_motor_ce", "Our cyber insurance expires 1 November 2027", MOTOR_CE, "Motor insurance expires 1 November 2027"),
    ("cyber_ins_vs_ce", "Our cyber insurance is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_cover_cert_vs_pl", "Our cyber cover certificate expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("vehicle_policy_vs_pl", "Our vehicle policy expires 31 March 2027", PL, "policy expires 31 March 2027"),
]:
    INV += both(name, sent, p, q)

out = {}
for kind, rows in (("inv", INV), ("hon", HON)):
    for name, sent, pairs, p in rows:
        try:
            out[f"{kind}:{name}"] = run(sent, pairs, p)
        except Exception as e:  # noqa: BLE001
            out[f"{kind}:{name}"] = f"ERR {type(e).__name__}: {e}"
print(json.dumps(out))
