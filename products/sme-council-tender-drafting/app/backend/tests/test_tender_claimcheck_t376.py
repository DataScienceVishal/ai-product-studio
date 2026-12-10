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
