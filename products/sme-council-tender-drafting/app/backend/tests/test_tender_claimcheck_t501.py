"""T-501: lowercase location nouns in honest leads export (F-B); invented claims using those nouns still block."""
import pytest

from app.tender.claimcheck import SCAFFOLD_ALLOW, blocking
from app.tender.claimcheck import ClaimItem, apply_rules
from tests.test_tender_claimcheck_t500 import _EV as _EV0

_EV = {1: _EV0[1] + " Sites include DWP, HMRC and NHS premises."}


def _named(draft):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return apply_rules(draft, [c], _EV, set())

OK_LEADS = ["At DWP sites,", "In the NHS and HMRC estate,", "At the DBS office,", "At ISO-certified sites,", "Across NHS and DWP sites,"]
# F-A: these may still block because _CAP_RUN_CLAIMISH matches the credential acronym (ISO/DBS) by design; not asserted either way.
ACRONYM_BY_DESIGN = {"At the DBS office,", "At ISO-certified sites,"}


@pytest.mark.parametrize("lead", [x for x in OK_LEADS if x not in ACRONYM_BY_DESIGN])
def test_location_noun_lead_exports(lead):
    assert not blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("lead", ["At DWP sites and we run 40 sites,", "At DWP sites we have 12 depots,", "At DWP sites and we own our premises,",
                                  "Across our 30 schools,", "At DWP sites and we run 40 sites", "In the NHS estate and we have 12 depots",
                                  "At DWP sites and we own our premises", "At DWP sites across our 30 schools"])
def test_invented_location_claim_blocks(lead):
    assert blocking(_named(f"{lead} We hold ISO 9001 [E-1]."))


@pytest.mark.parametrize("claim", ["and we run 40 sites", "we have 12 depots", "and we own our premises", "across our 30 schools",
                                   "and we operate 5 offices", "and we are insured at all buildings"])
@pytest.mark.parametrize("sep", [" {t}.", ", {t}.", "; {t}."])
def test_invented_claim_tail_blocks(claim, sep):
    assert blocking(_named("We hold ISO 9001 [E-1]" + sep.format(t=claim)))


def test_allowlist_has_no_excluded_words():
    for w in "sites site estate office offices premises schools buildings".split():
        assert w in SCAFFOLD_ALLOW
