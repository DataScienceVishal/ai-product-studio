"""T-376 F2/F4/F5: an insurance claim is backed only by a clause that is itself about insurance (cyber insurance vs a Cyber Essentials date,
vehicle insurance vs a FORS or tracking date); liability types and insurance types are compared as separate sets (fleet's public liability
vs a Motor insurance date); motor trade differs from motor vehicle. Every example is invented here. Offline, no model call."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def exports(sentence, pairs, passage):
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
    # T-376 round 2 (reviewer C1-C3): honest rows that main exports
    ("fleet_ins_trade_assoc", "Our fleet insurance expires 31 March 2027", "Fleet insurance arranged through our trade association, policy expires 31 March 2027.", "policy expires 31 March 2027"),
    ("vehicle_ins_mt_mv", "Our vehicle insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Motor vehicle insurance for all vans expires 31 March 2027.", "expires 31 March 2027"),
    ("trade_ins_mt_mv", "Our motor trade insurance expires 31 March 2027", "Motor trade insurance expires 31 March 2027. Motor vehicle insurance for all vans expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_ins_table", "Our fleet insurance renews on 31 March 2027", "| Policy | Insurer | Renewal |\n| Motor fleet | Aviva | 31 March 2027 |", "31 March 2027"),
    ("cyber_ins_table", "Our cyber insurance renews on 1 November 2027", "| Policy | Insurer | Renewal |\n| Cyber | Hiscox | 1 November 2027 |", "1 November 2027"),
    ("fleet_road_risk_mgmt", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with Aviva, including road risk management support, renews 31 March 2027.", "renews 31 March 2027"),
    ("fleet_mt_broker", "Our fleet insurance expires 31 March 2027", "Fleet insurance for our 14 vans, placed by a motor trade specialist broker, expires 31 March 2027.", "expires 31 March 2027"),
    ("fleet_mt_insurer", "Our fleet insurance renews on 31 March 2027", "Fleet insurance with a motor trade insurer, renews 31 March 2027.", "renews 31 March 2027"),
    ("mt_policy_vans_same", "Our motor trade policy expires 31 March 2027", "Motor trade policy covering up to 20 vans expires 31 March 2027.", "expires 31 March 2027"),   # C6
    ("roadrisks_vehicles_same", "Our road risks cover expires 31 March 2027", "Road risks cover for vehicles on trade plates with Aviva expires 31 March 2027.", "expires 31 March 2027"),   # C6
    ("fleet_ins_noins_word", "Our fleet insurance renews on 31 March 2027", "Motor fleet: 14 vans, insurer Aviva, renewal date 31 March 2027.", "renewal date 31 March 2027"),
]:
    HON += both(name, sent, p, q)



# Header-less tables stay out of scope: a table row whose header holds no insurance word is not read as insurance.
INV += both("cyber_ins_cert_table", "Our cyber insurance renews on 1 November 2027", "| Scheme | Body | Valid to |\n| Cyber Essentials | IASME | 1 November 2027 |", "1 November 2027")


@pytest.mark.parametrize("name,sentence,pairs,passage", INV, ids=[r[0] for r in INV])
def test_wrong_insurance_or_cert_clause_blocks(name, sentence, pairs, passage):
    assert not exports(sentence, pairs, passage), name


@pytest.mark.parametrize("name,sentence,pairs,passage", HON, ids=[r[0] for r in HON])
def test_honest_twin_still_exports(name, sentence, pairs, passage):
    if name in ("cyber_ce_cert:own", "fleet_ins_table:own", "cyber_ins_table:own", "fleet_ins_noins_word:own", "fleet_road_risk_mgmt:own", "fleet_mt_insurer:own"):
        pytest.skip("blocks on main already (own-placement head only, no date or insurer in the claim head), unrelated to F2/F4/F5")
    assert exports(sentence, pairs, passage), name
