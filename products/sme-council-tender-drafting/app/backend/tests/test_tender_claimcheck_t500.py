"""T-500: acronym credential tails BEFORE the claim, council endorsement, vague self-praise; honest capitalised leads still export."""
import pytest

from app.tender.claimcheck import blocking
from tests.test_tender_claimcheck_t292b import _iso

PREFIX_LEAKS = ["and we are BCorp", "and we are a B Corp", "and we have EL", "and we are on the DPS", "and we are ISO certified",
                "and we have CSCS", "and we hold DBS", "and BCorp", "and we are a B Corporation", "and we are on the DPS register"]
TAIL_LEAKS = ["with the support of the council", "with support of councils", "and we are trusted", "and we have experience",
              "and we are trusted by many", "and our experience", "and we've experience", "and we are BCorp", "and we are a B Corp"]
HONEST_LEADS = ["In Eastvale", "At Eastvale Borough Council", "Under Sarah Jones", "At Marlowe Fen Leisure Centre",
                "For Eastvale Borough Council"]
HONEST_TAILS = ["in our experience", "as set out in appendix 2", "run by the council", "as the council requires"]


@pytest.mark.parametrize("lead", PREFIX_LEAKS)
def test_prefix_acronym_tail_blocks(lead):
    assert blocking(_iso(f"{lead}, We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("tail", TAIL_LEAKS)
@pytest.mark.parametrize("sep", [" {t}.", ", {t}.", "; {t}."])
def test_tail_blocks(tail, sep):
    assert blocking(_iso("We hold ISO 9001 [E-1]" + sep.format(t=tail)))


@pytest.mark.parametrize("lead", HONEST_LEADS)
def test_honest_capitalised_lead_exports(lead):
    assert not blocking(_iso(f"{lead}, We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("tail", HONEST_TAILS)
def test_honest_tail_exports(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1], {tail}."))
