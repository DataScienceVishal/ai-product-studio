"""T-500: acronym credential tails BEFORE the claim, council endorsement, vague self-praise; honest capitalised leads still export."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking
from tests.test_tender_claimcheck_t292b import _iso

PREFIX_LEAKS = ["and we are BCorp", "and we are a B Corp", "and we have EL", "and we are on the DPS", "and we are ISO certified",
                "and we have CSCS", "and we hold DBS", "and BCorp", "and we are a B Corporation", "and we are on the DPS register"]
TAIL_LEAKS = ["with the support of the council", "with support of councils", "and we are trusted", "and we have experience",
              "and we are trusted by many", "and our experience", "and we've experience", "and we are BCorp", "and we are a B Corp"]
HONEST_TAILS = ["in our experience", "as set out", "see appendix B", "run by the council", "as the council requires"]


@pytest.mark.parametrize("lead", PREFIX_LEAKS)
def test_prefix_acronym_tail_blocks(lead):
    assert blocking(_iso(f"{lead}, We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("tail", TAIL_LEAKS)
@pytest.mark.parametrize("sep", [" {t}.", ", {t}.", "; {t}."])
def test_tail_blocks(tail, sep):
    assert blocking(_iso("We hold ISO 9001 [E-1]" + sep.format(t=tail)))


_EV = {1: "Our company holds ISO 9001 certification for quality management at Eastvale Borough Council, Marlowe Fen Leisure Centre, Sarah Jones, "
          "NHS Fife, McKenzie Cleaning, the DfE, the BBC, the UK and the EU."}


def _named(draft):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return apply_rules(draft, [c], _EV, set())


@pytest.mark.parametrize("lead", ["At Eastvale Borough Council and we are BCorp", "At Eastvale Borough Council we have EL", "In Eastvale we are on the DPS"])
def test_named_lead_with_acronym_tail_blocks(lead):
    assert blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("tail", HONEST_TAILS)
def test_honest_tail_exports(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1], {tail}."))


HONEST_LEADS = ["Across the UK,", "In the UK,", "For the NHS,", "At NHS Fife,", "For the DfE,", "In the EU,", "At the BBC,",
                "At McKenzie Cleaning,", "At Eastvale Borough Council,", "In Eastvale,",
                "Also across the UK,", "And in Eastvale,"]


@pytest.mark.parametrize("lead", HONEST_LEADS)
def test_honest_capitalised_lead_exports(lead):
    assert not blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("lead", ["Across the UK", "At NHS Fife"])
@pytest.mark.parametrize("tail", ["and we are BCorp", "and we are a B Corp", "and we have EL", "and we are on the DPS"])
def test_acronym_place_lead_with_leak_blocks(lead, tail):
    assert blocking(_named(f"{lead} {tail}, We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("sep", [" {t}.", ", {t}.", "; {t}."])
def test_support_from_council_blocks(sep):
    assert blocking(_iso("We hold ISO 9001 [E-1]" + sep.format(t="with support from the council")))


# Pre-existing on main (not from T-500's _CAP_RUN_CLAIMISH): these honest leads block via another rule. Follow-up on the board.
@pytest.mark.xfail(strict=True, reason="pre-existing honest false block on main; follow-up T-501")
@pytest.mark.parametrize("lead", ["Plus Dane Housing,", "In El Paso,"])
def test_honest_lead_pre_existing_block(lead):
    assert not blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))
