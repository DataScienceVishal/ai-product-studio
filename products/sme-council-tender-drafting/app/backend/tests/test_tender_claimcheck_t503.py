"""T-503: T-502 review follow-ups F1-F3 and S1 (hyphen suffix case-insensitive, hyphenated superlatives, honest suffixes export, quantifier leads)."""
import pytest

from app.tender.claimcheck import ClaimItem, apply_rules, blocking
from tests.test_tender_claimcheck_t500 import _EV as _EV0

_EV = {1: _EV0[1] + " Sites include DWP, HMRC and NHS premises. Leeds. Marlowe. Council. Acme Group. Lottery. Rolls-Royce. Stoke-on-Trent. Short-Run Press. Newcastle-under-Lyme. All Saints. All Saints Academy. All Saints Primary School. All Hallows. All Souls. Many Hands."}


def _draft(draft, ev=_EV):
    c = ClaimItem(span="We hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return blocking(apply_rules(draft, [c], ev, set()))


LEAKS = [
    # F1: Title-case / all-caps possession suffix
    "DWP-Owned sites,", "At DWP-Owned sites,", "At DWP-OWNED sites,", "At DWP-Leased premises,", "At Leeds-Managed sites,",
    # F2: hyphenated superlative compounds, ASCII and U+2010 / U+2011 hyphens
    "At Leeds's Biggest-Ever sites,", "At Leeds's Largest-Ever sites,", "At Leeds's Largest‐ever sites,", "At Leeds's Largest‑ever sites,",
    # F3: occupied / tenanted / maintained
    "At DWP-occupied sites,", "At DWP-tenanted sites,", "At DWP-Occupied sites,",
    # R1 B1: funding / backing / running by a named body is a claim about who holds the place
    "For Council-backed Acme Group,", "For Government-backed Acme Group,", "For DWP-funded Acme Group,", "As NHS-funded Acme,", "As Council-run Acme Group,",
    "At Acme-run sites,", "At Marlowe-run Leeds sites,",
    # T-501 S2: quantifier lead with no location noun
    "At Each DWP,", "At All DWP,", "At Both DWP,", "Across All DWP,",
]
HONEST = [
    # S1: "-based" is location, not possession
    "For Leeds-based Acme Group,", "At Council-maintained schools,", "At DWP-based sites,",
    # R1 L1: real names that start with a quantifier word
    "At All Saints,", "For All Saints,", "At All Saints Academy,", "For All Saints Primary School,", "At All Hallows,", "At All Souls,", "At Many Hands,",
    # F2: ordinary hyphenated names
    "At Rolls-Royce,", "At Stoke-on-Trent,", "At Newcastle-under-Lyme,",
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


@pytest.mark.parametrize("lead", ["At Council-funded schools,", "At NHS-funded sites,", "At Lottery-funded sites,", "At Council-run sites,", "At NHS-Run sites,", "At Short-Run Press,"])
def test_funded_run_descriptors_pinned_blocked(lead):
    """Accepted fail-closed cost (R1 B1): honest "Council-funded" / "Council-run" leads block again, because (Short-Run Press blocked on main too) "For DWP-funded Acme Group," and
    "At Acme-run sites," are leaks the rule must catch and the suffix list cannot tell the two apart."""
    assert _draft(f"{lead} We hold ISO 9001 [E-1].")


def test_quantifier_name_exemption_is_narrow():
    # 'At All Saints DWP,' blocks through another rule on main too, so it does not test the exemption;
    # a second quantifier in the same lead must still block even when the lead starts with an exempt name.
    assert _draft("At All DWP, We hold ISO 9001 [E-1].")
    assert _draft("At All Saints and All DWP, We hold ISO 9001 [E-1].")


def test_pronoun_half_stays_case_aware():
    from app.tender import claimcheck as c
    assert c._LEAD_POSSESS.search("Their DWP sites") and not c._LEAD_POSSESS.search("Theirsville")
    assert not c._LEAD_POSSESS.search("Mynydd") and not c._LEAD_POSSESS.search("MY")   # all-caps MY / HER left out on purpose (HER = Historic Environment Record)
    assert not c._LEAD_POSSESS.search("HER sites")


@pytest.mark.parametrize("suffix", ["led", "let", "staffed", "contracted", "based", "maintained"])
def test_suffixes_left_out_on_purpose(suffix):
    from app.tender import claimcheck as c
    assert not c._LEAD_POSSESS.search(f"Council-{suffix}")


def test_superlative_hyphen_parts():
    from app.tender import claimcheck as c
    assert c._superlative("Biggest-Ever") and c._superlative("Largest‐ever") and c._superlative("Largest‑Ever")
    assert not c._superlative("Rolls-Royce") and not c._superlative("Stoke-on-Trent") and not c._superlative("Short-Run")
