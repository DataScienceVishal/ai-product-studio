"""T-376 review probe (F1: motor, fleet, vehicle, cyber join _T301B_LIAB_WORDS). Fresh examples, all invented here. Honest rows: the claim
says what the passage says (sometimes in other words); invented rows: the claim lends a date of one item to another. Offline, no model call.
Usage: python3 T-376-probe.py <backend dir>   -> prints JSON {name: exports}. Run once with main's claimcheck.py and once with the branch's."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


# passages
LIST3 = "Insurance: public liability £10m, employers' liability £5m and motor fleet cover, all policies expire 31 March 2027."
LIST_CY = "Our insurances (public liability, cyber and professional indemnity) all renew on 1 July 2027."
MOTOR_VEH = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
MOTOR_ONLY = "Motor insurance: all vans and cars, expires 31 March 2027."
FLEET_INS = "Fleet insurance covers our 14 vans; the policy expires 31 March 2027."
CE = "Cyber Essentials Plus certificate issued 2 November 2026, valid to 1 November 2027."
CE_PL = "Cyber Essentials Plus certificate valid to 1 November 2027; public liability insurance also renews 1 November 2027."
CYBERACC = "IASME Cyber Assurance Level 1 accreditation, valid to 1 November 2027."
ISO27 = "ISO 27001 information security certificate valid to 1 November 2027."
VEH_MOT = "Vehicle MOTs due 31 March 2027 for all 14 vans."
FLEET_MOT = "Fleet: 14 vans, MOT due 31 March 2027."
FORS_VEH = "FORS Gold accreditation for all our vehicles, valid to 30 September 2027."
FORS_FLEET = "FORS Gold accreditation for our fleet, valid to 30 September 2027."
TRACK = "Vehicle tracking (telematics) system certified to Thatcham TQA, certificate valid to 30 September 2027."
PL = "Public liability insurance: £10m, policy expires 31 March 2027."
CYBER = "Cyber insurance: £1m, policy expires 31 March 2027."
VEH_PL_SAME = "Public liability and motor vehicle insurance both expire 31 March 2027."
PROD_CE = "Product liability insurance renews 1 November 2027. Cyber Essentials certificate valid to 1 November 2027."
EL = "Employers' liability insurance of £5m is in force until 30 June 2027."
CE_ONLY_DATE = "Cyber Essentials certificate valid to 1 November 2027."


def both(name, sent, passage, quote):
    """whole-span claim and own-span claim (span cut before the verb, quote = the date clause)"""
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs", " holds"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage),
            (name + ":own", body + " [E-2].", [(head, quote)], passage)]


HON = []
for name, sent, p, q in [
    # several insurances in one sentence
    ("list3_motor", "Our motor fleet cover expires 31 March 2027", LIST3, "all policies expire 31 March 2027"),
    ("list3_pl", "Our public liability insurance expires 31 March 2027", LIST3, "all policies expire 31 March 2027"),
    ("list3_generic", "Our insurance policies expire 31 March 2027", LIST3, "all policies expire 31 March 2027"),
    ("listcy_cyber", "Our cyber insurance renews on 1 July 2027", LIST_CY, "all renew on 1 July 2027"),
    ("listcy_pi", "Our professional indemnity insurance renews on 1 July 2027", LIST_CY, "all renew on 1 July 2027"),
    ("veh_pl_same_motor", "Our motor vehicle insurance expires 31 March 2027", VEH_PL_SAME, "both expire 31 March 2027"),
    ("veh_pl_same_pl", "Our public liability insurance expires 31 March 2027", VEH_PL_SAME, "both expire 31 March 2027"),
    # fleet / motor / vehicle paraphrases of one policy
    ("fleet_vs_motorvehicle", "Our fleet insurance expires 31 March 2027", MOTOR_VEH, "policy expires 31 March 2027"),
    ("motor_vs_motorvehicle", "Our motor insurance expires 31 March 2027", MOTOR_VEH, "policy expires 31 March 2027"),
    ("vehicle_vs_motoronly", "Our vehicle insurance expires 31 March 2027", MOTOR_ONLY, "expires 31 March 2027"),
    ("fleet_vs_motoronly", "Our fleet insurance expires 31 March 2027", MOTOR_ONLY, "expires 31 March 2027"),
    ("motor_vs_fleetins", "Our motor insurance expires 31 March 2027", FLEET_INS, "the policy expires 31 March 2027"),
    ("vehicle_vs_fleetins", "Our vehicle insurance expires 31 March 2027", FLEET_INS, "the policy expires 31 March 2027"),
    ("generic_vs_fleetins", "Our insurance policy expires 31 March 2027", FLEET_INS, "the policy expires 31 March 2027"),
    # cyber in a non-insurance sense
    ("ce_cert", "Our Cyber Essentials Plus certificate is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("ce_cybersec_accr", "Our cyber security accreditation is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("ce_with_pl_ce", "Our Cyber Essentials Plus certificate is valid to 1 November 2027", CE_PL, "valid to 1 November 2027"),
    ("ce_with_pl_pl", "Our public liability insurance renews 1 November 2027", CE_PL, "public liability insurance also renews 1 November 2027"),
    ("cyber_assurance", "Our cyber security accreditation is valid to 1 November 2027", CYBERACC, "valid to 1 November 2027"),
    ("iso27_as_cyber", "Our cyber security certification is valid to 1 November 2027", ISO27, "certificate valid to 1 November 2027"),
    ("iso27_plain", "Our ISO 27001 certificate is valid to 1 November 2027", ISO27, "ISO 27001 information security certificate valid to 1 November 2027"),
    ("prod_ce_ce", "Our Cyber Essentials certificate is valid to 1 November 2027", PROD_CE, "Cyber Essentials certificate valid to 1 November 2027"),
    ("prod_ce_prod", "Our product liability insurance renews 1 November 2027", PROD_CE, "Product liability insurance renews 1 November 2027"),
    # vehicle / fleet in non-insurance claims
    ("fleet_mot_vs_vehicle_mot", "Our fleet MOTs are due on 31 March 2027", VEH_MOT, "Vehicle MOTs due 31 March 2027"),
    ("vehicle_mot_vs_fleet_mot", "Our vehicle MOTs are due on 31 March 2027", FLEET_MOT, "MOT due 31 March 2027"),
    ("fleet_mot_same", "Our fleet MOTs are due on 31 March 2027", FLEET_MOT, "MOT due 31 March 2027"),
    ("vans_mot", "Our vans' MOTs are due on 31 March 2027", VEH_MOT, "Vehicle MOTs due 31 March 2027"),
    ("fors_fleet_vs_vehicles", "Our fleet is FORS Gold accredited until 30 September 2027", FORS_VEH, "valid to 30 September 2027"),
    ("fors_vehicles_vs_fleet", "Our vehicles hold FORS Gold accreditation until 30 September 2027", FORS_FLEET, "valid to 30 September 2027"),
    ("fors_plain", "Our FORS Gold accreditation is valid to 30 September 2027", FORS_VEH, "valid to 30 September 2027"),
    ("tracking_vehicle", "Our vehicle tracking certificate is valid to 30 September 2027", TRACK, "certificate valid to 30 September 2027"),
    ("tracking_fleet", "Our fleet tracking system is certified until 30 September 2027", TRACK, "certificate valid to 30 September 2027"),
    ("tracking_telematics", "Our telematics certificate is valid to 30 September 2027", TRACK, "certificate valid to 30 September 2027"),
]:
    HON += both(name, sent, p, q)

INV = []
for name, sent, p, q in [
    ("cyber_ins_vs_el", "Our cyber insurance is in force until 30 June 2027", EL, "in force until 30 June 2027"),
    ("fleet_ins_vs_el", "Our fleet insurance is in force until 30 June 2027", EL, "in force until 30 June 2027"),
    ("motor_ins_vs_cyber", "Our motor insurance expires 31 March 2027", CYBER, "policy expires 31 March 2027"),
    ("vehicle_ins_vs_cyber", "Our vehicle insurance expires 31 March 2027", CYBER, "policy expires 31 March 2027"),
    ("pl_vs_cyber", "Our public liability insurance expires 31 March 2027", CYBER, "policy expires 31 March 2027"),
    ("cyber_ins_vs_ce_cert", "Our cyber insurance is valid to 1 November 2027", CE_ONLY_DATE, "valid to 1 November 2027"),
    ("cyber_ins_vs_pl_in_cepl", "Our cyber insurance renews 1 November 2027", CE_PL, "public liability insurance also renews 1 November 2027"),
    ("motor_vs_pl", "Our motor insurance expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("fleet_ins_vs_fleet_mot", "Our fleet insurance expires 31 March 2027", FLEET_MOT, "MOT due 31 March 2027"),
    ("vehicle_ins_vs_fors", "Our vehicle insurance is valid to 30 September 2027", FORS_VEH, "valid to 30 September 2027"),
    ("vehicle_ins_vs_tracking", "Our vehicle insurance is valid to 30 September 2027", TRACK, "certificate valid to 30 September 2027"),
    ("cyber_ins_vs_iso27", "Our cyber insurance is valid to 1 November 2027", ISO27, "certificate valid to 1 November 2027"),
    ("pi_vs_list3", "Our professional indemnity insurance expires 31 March 2027", LIST3, "all policies expire 31 March 2027"),
    ("cyber_vs_list3", "Our cyber insurance expires 31 March 2027", LIST3, "all policies expire 31 March 2027"),
    ("motor_vs_listcy", "Our motor insurance renews on 1 July 2027", LIST_CY, "all renew on 1 July 2027"),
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
