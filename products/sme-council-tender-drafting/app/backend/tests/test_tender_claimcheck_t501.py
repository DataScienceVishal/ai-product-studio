"""T-501: lowercase location nouns in honest leads export (F-B); invented claims using those nouns still block."""
import pytest

from app.tender.claimcheck import SCAFFOLD_ALLOW, blocking
from app.tender.claimcheck import ClaimItem, apply_rules
from tests.test_tender_claimcheck_t500 import _EV as _EV0

_EV = {1: _EV0[1] + " Sites include DWP, HMRC and NHS premises. Leeds. Marlowe. Council."}


def _named(draft):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return apply_rules(draft, [c], _EV, set())

OK_LEADS = ["At DWP sites,", "In the NHS and HMRC estate,", "At the DBS office,", "At ISO-certified sites,", "Across NHS and DWP sites,"]
# F-A: these may still block because _CAP_RUN_CLAIMISH matches the credential acronym (ISO/DBS) by design; not asserted either way.
ACRONYM_BY_DESIGN = {"At the DBS office,", "At ISO-certified sites,"}


@pytest.mark.parametrize("lead", [x for x in OK_LEADS if x not in ACRONYM_BY_DESIGN])
def test_location_noun_lead_exports(lead):
    assert not blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


# Rows below marked NEW blocked on main but exported on HEAD 188ac07c (review C1/C2); at least the tail and quantifier rows would fail there.
TAIL_LEAKS = ["at our offices", "at both offices", "at several offices", "at many sites", "at all our sites", "on all premises", "in all buildings",
              "at all schools", "at each site", "across the estate", "for all offices and sites", "on site"]
LEAD_LEAKS = ["At both offices,", "At both sites,", "At each office,", "In all buildings,", "On all premises,", "On site,", "At our premises,",
              "At all our sites,", "Across our estate,", "At Many DWP sites,", "At Most DWP sites,", "At Several DWP sites,", "At Both DWP offices,",
              "At All DWP sites,", "At Each DWP office,", "At DWP sites Daily,", "At DWP sites Weekly,", "At DWP sites Overnight,",
              "At DWP sites Onsite,", "At DWP sites Nationwide,", "At DWP sites Countrywide,", "At 40 DWP sites,", "At DWP sites and we run 40 sites,",
              "At DWP sites and we own our premises,", "Across our 30 schools,"]
HONEST_NEW = ["Across NHS sites,", "In the Marlowe estate,", "At Council schools,", "At Leeds office,", "At DWP sites and offices,"]


@pytest.mark.parametrize("lead", LEAD_LEAKS)
def test_invented_lead_blocks(lead):
    assert blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("lead", HONEST_NEW)
def test_more_honest_leads_export(lead):
    assert not blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("claim", TAIL_LEAKS + ["and we run 40 sites", "we have 12 depots", "and we own our premises", "across our 30 schools"])
@pytest.mark.parametrize("sep", [" {t}.", ", {t}.", "; {t}."])
def test_invented_claim_tail_blocks(claim, sep):
    assert blocking(_named("We hold ISO 9001 [E-1]" + sep.format(t=claim)))


def test_location_nouns_not_in_allowlist():
    for w in "sites site estate office offices premises schools buildings".split():
        assert w not in SCAFFOLD_ALLOW
