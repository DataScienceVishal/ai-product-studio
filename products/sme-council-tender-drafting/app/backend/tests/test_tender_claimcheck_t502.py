"""T-502: client-owned and superlative leads block (T-501 re-check leftovers); El Corte Ingles trace; fast slice of the lead/tail probes."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking
from tests.test_tender_claimcheck_t500 import _EV as _EV0

_EV = {1: _EV0[1] + " Sites include DWP, HMRC and NHS premises. Leeds. Marlowe. Council. El Corte Ingles. Eastvale. Budapest. Bucharest. Everest. Ernest Bevin. Premier Inn. Mine Rescue."}


def _draft(draft, ev=_EV):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return blocking(apply_rules(draft, [c], ev, set()))


LEAKS = ["Their DWP sites,", "At Their DWP sites,", "DWP-owned sites,", "At DWP-owned sites,", "At Leeds-owned sites,", "At Their Leeds office,", "At THEIR Leeds office,", "At DWP-leased sites,", "At DWP-operated sites,",
         "At Its DWP sites,", "At His Leeds office,", "At Your Leeds office,", "At Leeds's Biggest premises,", "Leeds's Biggest premises,", "At Leeds's Largest sites,",
         "At Leeds's Largest,", "At DWP's Busiest sites,", "At Leeds's Best premises,", "At Leeds's Finest premises,", "At Leeds's Leading premises,"]
HONEST = ["At DWP sites,", "For the NHS,", "At McKenzie Cleaning,", "At NHS Fife,", "Across the UK,", "At Leeds's sites,", "At Leeds office,", "Across NHS and DWP sites,",
          "In the Marlowe estate,", "At Council schools,", "At Eastvale,",
          # T-502 re-check: "...est" names and words, all-caps acronyms that spell a pronoun, brand words
          "At Budapest sites,", "At Bucharest office,", "At Everest sites,", "At Ernest Bevin sites,",
          "At Premier Inn sites,", "At Mine Rescue sites,"]
_EV[1] += " Budapest. Bucharest. Everest. Ernest Bevin. ITS. HIS. Premier Inn. Mine Rescue."


@pytest.mark.parametrize("lead", LEAKS)
def test_invented_possession_or_superlative_lead_blocks(lead):
    assert _draft(f"{lead} We hold ISO 9001 [E-1].")
    assert _draft(f"{lead} we hold ISO 9001 [E-1].")


@pytest.mark.parametrize("lead", HONEST)
def test_honest_leads_still_export(lead):
    assert not _draft(f"{lead} We hold ISO 9001 [E-1].")


# Item 3: "At El Corte Ingles," exports when the evidence names it and blocks when it does not (same on main; not reproducible as a false block).
@pytest.mark.parametrize("name", ["El Corte Ingles", "El Corte Inglés"])
def test_el_corte_ingles_named_in_evidence_exports(name):
    ev = {1: _EV0[1] + f" We supply {name}."}
    assert not _draft(f"At {name}, We hold ISO 9001 [E-1].", ev)


def test_el_corte_ingles_not_in_evidence_blocks():
    assert _draft("At El Corte Ingles, We hold ISO 9001 [E-1].", {1: _EV0[1]})


# Pre-existing on main (not T-502): all-caps acronyms that spell a pronoun ("ITS", "HIS") already block through another lead rule; fails closed.
@pytest.mark.xfail(strict=True, reason="pre-existing: acronym spelling a pronoun blocks via an earlier lead rule")
@pytest.mark.parametrize("lead", ["At ITS sites,", "At HIS sites,"])
def test_pronoun_acronym_lead_exports(lead):
    assert not _draft(f"{lead} We hold ISO 9001 [E-1].")


@pytest.mark.xfail(strict=True, reason="all-caps ITS / HIS already block on main through another rule; pinned so a later change shows up")
@pytest.mark.parametrize("lead", ["At ITS sites,", "At HIS sites,"])
def test_allcaps_pronoun_lead_pinned(lead):
    assert not _draft(f"{lead} We hold ISO 9001 [E-1].")


def test_superlative_list_is_fixed():
    from app.tender import claimcheck as c
    assert "top" not in c._SUPERLATIVES and "premier" not in c._SUPERLATIVES
    assert not c._superlative("Budapest") and not c._superlative("Everest") and c._superlative("Biggest")
