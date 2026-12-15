"""T-503: T-502 review follow-ups F1-F3 and S1 (hyphen suffix case-insensitive, hyphenated superlatives, honest suffixes export, quantifier leads)."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking
from tests.test_tender_claimcheck_t500 import _EV as _EV0

_EV = {1: _EV0[1] + " Sites include DWP, HMRC and NHS premises. Leeds. Marlowe. Council. Acme Group. Lottery. Rolls-Royce. Stoke-on-Trent. Short-Run Press. Newcastle-under-Lyme."}


def _draft(draft, ev=_EV):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return blocking(apply_rules(draft, [c], ev, set()))


LEAKS = [
    # F1: Title-case / all-caps possession suffix
    "DWP-Owned sites,", "At DWP-Owned sites,", "At DWP-OWNED sites,", "At DWP-Leased premises,", "At Leeds-Managed sites,",
    # F2: hyphenated superlative compounds, ASCII and U+2010 / U+2011 hyphens
    "At Leeds's Biggest-Ever sites,", "At Leeds's Largest-Ever sites,", "At Leeds's Largest‐ever sites,", "At Leeds's Largest‑ever sites,",
    # F3: occupied / tenanted / maintained
    "At DWP-occupied sites,", "At DWP-tenanted sites,", "At DWP-maintained premises,", "At DWP-Occupied sites,",
    # T-501 S2: quantifier lead with no location noun
    "At Each DWP,", "At All DWP,", "At Both DWP,", "Across All DWP,",
]
HONEST = [
    # S1: descriptors of location, funding or operation, not possession
    "For Leeds-based Acme Group,", "At Council-funded schools,", "At NHS-funded sites,", "At Lottery-funded sites,", "At Council-run sites,",
    # F2: ordinary hyphenated names
    "At Rolls-Royce,", "At Stoke-on-Trent,", "At Short-Run Press,", "At Newcastle-under-Lyme,",
    # unchanged honest leads
    "At DWP sites,", "For the NHS,", "At Leeds's sites,",
]


@pytest.mark.parametrize("lead", LEAKS)
def test_leak_leads_block(lead):
    assert _draft(f"{lead} We hold ISO 9001 [E-1].")
    assert _draft(f"{lead} we hold ISO 9001 [E-1].")


@pytest.mark.parametrize("lead", HONEST)
def test_honest_leads_export(lead):
    assert not _draft(f"{lead} We hold ISO 9001 [E-1].")


def test_nhs_run_title_case_no_longer_hits_suffix_rule():
    # recorded outcome: with "run" off the suffix list, "At NHS-Run sites," exports (accepted either way in the T-503 brief)
    assert not _draft("At NHS-Run sites, We hold ISO 9001 [E-1].")


def test_pronoun_half_stays_case_aware():
    from app.tender import claimcheck as c
    assert c._LEAD_POSSESS.search("Their DWP sites") and not c._LEAD_POSSESS.search("Theirsville")
    assert not c._LEAD_POSSESS.search("Mynydd") and not c._LEAD_POSSESS.search("MY")   # all-caps MY / HER left out on purpose (HER = Historic Environment Record)
    assert not c._LEAD_POSSESS.search("HER sites")


@pytest.mark.parametrize("suffix", ["led", "let", "staffed", "contracted", "based", "backed", "funded", "run"])
def test_suffixes_left_out_on_purpose(suffix):
    from app.tender import claimcheck as c
    assert not c._LEAD_POSSESS.search(f"Council-{suffix}")


def test_superlative_hyphen_parts():
    from app.tender import claimcheck as c
    assert c._superlative("Biggest-Ever") and c._superlative("Largest‐ever") and c._superlative("Largest‑Ever")
    assert not c._superlative("Rolls-Royce") and not c._superlative("Stoke-on-Trent") and not c._superlative("Short-Run")
