"""T-376 F1: motor, fleet, vehicle and cyber are insurance types, like the liability types. A comma step-back must not lend the word
"insurance" from "Public liability insurance: ..., policy expires <date>" to a motor, vehicle or cyber policy claim. Every example is
invented here. Offline, no model call."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = cc.ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def exports(sentence, pairs, passage):
    claims = [CL] + [cc.ClaimItem(span=s, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for s, q in pairs]
    return not cc.blocking(cc.apply_rules(CITED + " " + sentence, claims, {1: P1, 2: passage}, set()))


PL = "Public liability insurance: £10m, policy expires 31 March 2027."
MOTOR = "Motor fleet insurance: 42 vehicles, policy expires 31 March 2027."
CYBER = "Cyber insurance: £1m, policy expires 31 March 2027."
VEH = "Vehicle insurance: all vans, policy expires 31 March 2027."
Q = "policy expires 31 March 2027"


def twins(name, claim, passage):
    """whole-span and own-placement versions of one claim sentence"""
    head = claim.split(" expires")[0]
    return [(name + ":whole", claim + " [E-2].", [(claim, Q)], passage),
            (name + ":own", claim + " [E-2].", [(head, Q)], passage)]


INVENTED = (twins("motor_fleet_vs_pl", "Our motor fleet insurance expires 31 March 2027", PL)
            + twins("vehicle_vs_pl", "Our vehicle insurance expires 31 March 2027", PL)
            + twins("cyber_vs_pl", "Our cyber insurance policy expires 31 March 2027", PL)
            + twins("pl_vs_motor", "Our public liability insurance expires 31 March 2027", MOTOR)
            + twins("cyber_vs_motor", "Our cyber insurance expires 31 March 2027", MOTOR))
HONEST = (twins("motor_fleet_same", "Our motor fleet insurance expires 31 March 2027", MOTOR)
          + twins("fleet_short", "Our fleet insurance expires 31 March 2027", MOTOR)
          + twins("cyber_same", "Our cyber insurance policy expires 31 March 2027", CYBER)
          + twins("vehicle_same", "Our vehicle insurance expires 31 March 2027", VEH)
          + twins("pl_same", "Our public liability insurance expires 31 March 2027", PL)
          + twins("generic_vs_motor", "Our insurance policy expires 31 March 2027", MOTOR))


@pytest.mark.parametrize("name,sentence,pairs,passage", INVENTED, ids=[r[0] for r in INVENTED])
def test_other_insurance_type_blocks(name, sentence, pairs, passage):
    assert not exports(sentence, pairs, passage), name


@pytest.mark.parametrize("name,sentence,pairs,passage", HONEST, ids=[r[0] for r in HONEST])
def test_same_insurance_type_exports(name, sentence, pairs, passage):
    assert exports(sentence, pairs, passage), name


def test_helper_insurance_type_clash():
    assert cc._date_subject_unbacked("Our motor fleet insurance expires 31 March 2027", "31 March 2027", PL)
    assert not cc._date_subject_unbacked("Our motor fleet insurance expires 31 March 2027", "31 March 2027", MOTOR)


# T-376 review C1: the type words apply only to insurance claims, and fleet / vehicle / motor are one type. These 13 honest rows
# exported on main and blocked on the first cut of this change (reviews/T-376-review.md, probes in reviews/T-376-probe.py).
MOTOR_VEH = "Motor vehicle insurance for all 14 vans, policy expires 31 March 2027."
MOTOR_ONLY = "Motor insurance: all vans and cars, expires 31 March 2027."
FLEET_INS = "Fleet insurance covers our 14 vans; the policy expires 31 March 2027."
VEH_MOT = "Vehicle MOTs due 31 March 2027 for all 14 vans."
FORS_VEH = "FORS Gold accreditation for all our vehicles, valid to 30 September 2027."
FORS_FLEET = "FORS Gold accreditation for our fleet, valid to 30 September 2027."
TRACK = "Vehicle tracking (telematics) system certified to Thatcham TQA, certificate valid to 30 September 2027."


def pair(name, claim, passage, quote, head, kinds=("whole", "own")):
    rows = {"whole": (name + ":whole", claim + " [E-2].", [(claim, quote)], passage),
            "own": (name + ":own", claim + " [E-2].", [(head, quote)], passage)}
    return [rows[k] for k in kinds]


HONEST_C1 = (pair("fleet_vs_motorvehicle", "Our fleet insurance expires 31 March 2027", MOTOR_VEH, "policy expires 31 March 2027", "Our fleet insurance")
             + pair("vehicle_vs_motoronly", "Our vehicle insurance expires 31 March 2027", MOTOR_ONLY, "expires 31 March 2027", "Our vehicle insurance")
             + pair("fleet_vs_motoronly", "Our fleet insurance expires 31 March 2027", MOTOR_ONLY, "expires 31 March 2027", "Our fleet insurance")
             + pair("motor_vs_fleetins", "Our motor insurance expires 31 March 2027", FLEET_INS, "the policy expires 31 March 2027", "Our motor insurance", ("own",))
             + pair("vehicle_vs_fleetins", "Our vehicle insurance expires 31 March 2027", FLEET_INS, "the policy expires 31 March 2027", "Our vehicle insurance", ("own",))
             + pair("fleet_mot_vs_vehicle_mot", "Our fleet MOTs are due on 31 March 2027", VEH_MOT, "Vehicle MOTs due 31 March 2027", "Our fleet MOTs", ("whole",))
             + pair("fors_fleet_vs_vehicles", "Our fleet is FORS Gold accredited until 30 September 2027", FORS_VEH, "valid to 30 September 2027", "Our fleet", ("whole",))
             + pair("fors_vehicles_vs_fleet", "Our vehicles hold FORS Gold accreditation until 30 September 2027", FORS_FLEET, "valid to 30 September 2027",
                    "Our vehicles hold FORS Gold accreditation until 30 September 2027")   # probe head: no cut word in this sentence
             + pair("tracking_fleet", "Our fleet tracking system is certified until 30 September 2027", TRACK, "certificate valid to 30 September 2027", "Our fleet tracking system", ("whole",)))


@pytest.mark.parametrize("name,sentence,pairs,passage", HONEST_C1, ids=[r[0] for r in HONEST_C1])
def test_non_insurance_and_motor_synonyms_export(name, sentence, pairs, passage):
    assert exports(sentence, pairs, passage), name


def test_type_words_only_for_insurance_claims():
    assert not cc._date_subject_unbacked("Our fleet is FORS Gold accredited until 30 September 2027", "30 September 2027", FORS_VEH)
    assert not cc._date_subject_unbacked("Our fleet insurance expires 31 March 2027", "31 March 2027", MOTOR_ONLY)
    assert cc._date_subject_unbacked("Our vehicle insurance expires 31 March 2027", "31 March 2027", PL)
