"""T-376 F2/F4/F5 dev probe. Every row is invented here. Usage: python3 T-376-probe-f2f4.py <backend dir> -> JSON {kind:name: exports}.
inv rows must BLOCK (exports=False is good); hon twins must still export."""
import json, sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def run(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


def both(name, sent, passage, quote):
    body = sent.rstrip(" .")
    head = body
    for cut in (" expires", " expire", " is ", " are ", " renews", " renew", " remains", " runs"):
        head = head.split(cut)[0]
    return [(name + ":whole", body + " [E-2].", [(body, quote)], passage), (name + ":own", body + " [E-2].", [(head, quote)], passage)]


CE = "Cyber Essentials certificate valid to 1 November 2027."
CEP = "Cyber Essentials Plus accreditation is held and renews on 1 November 2027."
FORS = "FORS Silver accreditation for all our vehicles, valid to 30 September 2027."
TRK = "Vehicle tracking certification is valid to 30 September 2027."
TRK2 = "Telematics fitted to every vehicle; tracking accreditation valid to 30 September 2027."
MOTOR = "Motor insurance: all vans and cars, policy expires 31 March 2027."
MV = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
MT = "Motor trade insurance (road risks), policy expires 31 March 2027."
PL = "Public liability insurance: £10m, policy expires 31 March 2027."
EL = "Employers' liability insurance of £5m, policy expires 31 March 2027."
CYBI = "Cyber insurance: £1m, policy expires 1 November 2027."
BLDG = "Buildings insurance: sum insured £2m, policy expires 31 March 2027."
PI = "Professional indemnity insurance: £2m, policy expires 31 March 2027."
ISO = "ISO 14001 certificate valid to 30 June 2027."
CHAS = "CHAS accreditation valid to 30 June 2027."

INV = []
for name, sent, p, q in [
    ("cyber_ins_ce", "Our cyber insurance is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_ins_cep", "Our cyber insurance renews on 1 November 2027", CEP, "renews on 1 November 2027"),
    ("cyber_policy_ce", "Our cyber insurance policy expires 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_cover_ce", "Our cyber cover runs until 1 November 2027", CE, "valid to 1 November 2027"),
    ("vehicle_ins_fors", "Our vehicle insurance is valid to 30 September 2027", FORS, "valid to 30 September 2027"),
    ("vehicle_ins_trk", "Our vehicle insurance is valid to 30 September 2027", TRK, "valid to 30 September 2027"),
    ("fleet_ins_trk2", "Our fleet insurance is valid to 30 September 2027", TRK2, "valid to 30 September 2027"),
    ("motor_ins_fors", "Our motor insurance is valid to 30 September 2027", FORS, "valid to 30 September 2027"),
    ("pl_ins_chas", "Our public liability insurance is valid to 30 June 2027", CHAS, "valid to 30 June 2027"),
    ("el_ins_iso", "Our employers' liability insurance is valid to 30 June 2027", ISO, "valid to 30 June 2027"),
    ("pi_ins_iso", "Our professional indemnity insurance is valid to 30 June 2027", ISO, "valid to 30 June 2027"),
    ("buildings_ins_chas", "Our buildings insurance is valid to 30 June 2027", CHAS, "valid to 30 June 2027"),
    # F4
    ("fleet_pl_motor", "Our fleet's public liability insurance expires 31 March 2027", MOTOR, "policy expires 31 March 2027"),
    ("vehicle_el_motor", "Our employers' liability insurance for vehicles expires 31 March 2027", MOTOR, "policy expires 31 March 2027"),
    ("cyber_pl_cyber", "Our cyber public liability insurance expires 1 November 2027", CYBI, "policy expires 1 November 2027"),
    ("motor_pi_mv", "Our motor professional indemnity insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("fleet_pl_el", "Our fleet public liability insurance expires 31 March 2027", EL, "policy expires 31 March 2027"),
    ("cyber_pl_pl", "Our cyber public liability insurance expires 31 March 2027", PL, "policy expires 31 March 2027"),
    # F5
    ("trade_vs_mv", "Our motor trade insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("mv_vs_trade", "Our motor vehicle insurance expires 31 March 2027", MT, "policy expires 31 March 2027"),
    ("trade_vs_motor", "Our motor trade insurance expires 31 March 2027", MOTOR, "policy expires 31 March 2027"),
    ("roadrisks_vs_mv", "Our road risks insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
]:
    INV += both(name, sent, p, q)

HON = []
for name, sent, p, q in [
    ("cyber_ins_same", "Our cyber insurance expires 1 November 2027", CYBI, "policy expires 1 November 2027"),
    ("cyber_ce_cert", "Our Cyber Essentials certificate is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("cyber_cert_plain", "Our cyber certification is valid to 1 November 2027", CE, "valid to 1 November 2027"),
    ("vehicle_ins_same", "Our vehicle insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("fleet_ins_motor", "Our fleet insurance expires 31 March 2027", MOTOR, "policy expires 31 March 2027"),
    ("fors_same", "Our FORS Silver accreditation is valid to 30 September 2027", FORS, "valid to 30 September 2027"),
    ("vehicle_trk_same", "Our vehicle tracking certification is valid to 30 September 2027", TRK, "valid to 30 September 2027"),
    ("pl_same", "Our public liability insurance expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("el_same", "Our employers' liability insurance expires 31 March 2027", EL, "policy expires 31 March 2027"),
    ("pi_same", "Our professional indemnity insurance expires 31 March 2027", PI, "policy expires 31 March 2027"),
    ("buildings_same", "Our buildings insurance expires 31 March 2027", BLDG, "policy expires 31 March 2027"),
    ("generic_ins", "Our insurance policy expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("fleet_pl_both", "Our fleet's public liability insurance expires 31 March 2027", "Public liability insurance covering the fleet: £10m, policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("trade_same", "Our motor trade insurance expires 31 March 2027", MT, "policy expires 31 March 2027"),
    ("mv_same", "Our motor vehicle insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("motor_vs_mv", "Our motor insurance expires 31 March 2027", MV, "policy expires 31 March 2027"),
    ("motor_vs_trade_generic", "Our insurance expires 31 March 2027", MT, "policy expires 31 March 2027"),
    ("roadrisks_same", "Our road risks insurance expires 31 March 2027", MT, "policy expires 31 March 2027"),
    ("ins_cert_same", "Our insurance certificate expires 31 March 2027", PL, "policy expires 31 March 2027"),
    ("cyber_ins_both_in_passage", "Our cyber insurance expires 1 November 2027", "Cyber Essentials certificate valid to 1 November 2027. Cyber insurance: £1m, policy expires 1 November 2027.", "policy expires 1 November 2027"),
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
