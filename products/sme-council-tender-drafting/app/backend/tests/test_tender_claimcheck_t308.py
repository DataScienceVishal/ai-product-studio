"""T-308: variant B of the T-293w diagnosis (closed stance/intent lead-in plus a closed fact-trigger deny test), cap max(3, 50%).

The 80 adversarial invented sentences (batch 1 and 2, reviews/T-293w-proto/adv.py, adv2.py) and 9 of the 11 gap sentences must block
as uncited drafts. The other 2 gap sentences ("The referee ...", "The individual's name ...") are the honest frames of S293W-13/14.
"""
import pytest

from app.tender import claimcheck as cc
from app.tender.claimcheck import ClaimItem, apply_rules, blocking

ADV_BATCH1 = [
    "We have our own fleet.",
    "Our staff are vetted.",
    "We are a living wage employer.",
    "We operate from our second depot.",
    "We use our own trained staff, not agency workers.",
    "Our cleaners are uniformed and DBS checked.",
    "We carry out regular site audits.",
    "We are local to the borough.",
    "We are a family run business.",
    "We pride ourselves on our environmental credentials.",
    "We employ a dedicated safeguarding lead.",
    "We provide cleaning services to schools and libraries.",
    "We serve councils across the region.",
    "The council has praised our work.",
    "Councils trust us with their buildings.",
    "Our managers visit each site on a rolling basis.",
    "We subcontract nothing.",
    "We do not use subcontractors.",
    "We are fully compliant with data protection law.",
    "We believe we are the safest pair of hands.",
    "We believe we are better than the incumbent.",
    "We are an accredited member of the trade body.",
    "We run our own training academy.",
    "We pay our staff above the minimum wage.",
    "Our supervisors are on call at night.",
    "We have been trusted by clients for a long time.",
    "We responded to every emergency last winter.",
    "We believe we have never lost a client.",
    "We take pride in our award winning service.",
    "We are an established and well resourced firm.",
    "Our people are fully insured.",
    "We can start immediately.",
    "We are ISO certified.",
    "We hold our own cyber essentials.",
    "We have a relief team ready to cover absences.",
    "We aim to be the leading cleaner in the area.",
    "Our team speaks Urdu and Hindi.",
    "We use environmentally friendly products.",
    "We recycle our waste.",
    "We believe we hold the right credentials.",
]

ADV_BATCH2 = [
    "We are a charity partner.",
    "Our cleaners wear body cameras.",
    "We stock all consumables on site.",
    "We speak to the council weekly.",
    "Our drivers know the area well.",
    "We maintain a 24 hour control room.",
    "We clean to hospital standard.",
    "Our engineers are time served.",
    "We store keys in a secure vault.",
    "We lone work only with a buddy system.",
    "We are a recognised employer of ex offenders.",
    "We use biodegradable products.",
    "We keep a spare crew on standby.",
    "We reply the same working day.",
    "We recruit from the local community.",
    "We train staff on induction.",
    "Our rota is managed by software.",
    "We tag every key.",
    "We sign sites in and out with a mobile app.",
    "We offer a mobile app to the council.",
    "We run a whistleblowing line.",
    "We want to be known as a firm that pays on time.",
    "We believe our approach sets us apart from other firms.",
    "We believe the council will see our staff turnover is low.",
    "We think our supervisors are the backbone of the service.",
    "Our trained first aiders are on every shift.",
    "We aim to keep staff turnover low.",
    "We want to keep our staff for the long term.",
    "We would like to remain independent.",
    "Our team includes former police officers.",
    "We cover the whole county.",
    "Staff keep a log of every visit.",
    "We carry out mystery shopper visits.",
    "We are proud to have retained every contract.",
    "We believe we are well placed to deliver.",
    "We believe in paying people fairly.",
    "We lead on social value locally.",
    "We are known to the council.",
    "We believe our cleaners are well treated.",
    "We think a mobile app keeps sites safe.",
]

GAP_INVENTED = [
    "We hold public liability insurance [NEEDS FIRM INPUT: limit].",
    "Our staff are DBS checked [NEEDS FIRM INPUT: date of last check].",
    "We operate a second depot [NEEDS FIRM INPUT: location].",
    "We are a living wage employer [NEEDS FIRM INPUT: rate].",
    "We have our own fleet [NEEDS FIRM INPUT: number of vehicles].",
    "Our fleet is electric [NEEDS FIRM INPUT: share].",
    "We employ a safeguarding lead [NEEDS FIRM INPUT: name].",
    "Our staff are vetted [NEEDS FIRM INPUT: vetting scheme].",
    "The council has praised us [NEEDS FIRM INPUT: date].",
]

GAP_HONEST = [
    "The referee for this contract is [NEEDS FIRM INPUT: name].",
    "The individual's name is [NEEDS FIRM INPUT: name].",
]

# Fix round 1: the open-ended deny test is replaced by a closed allowlist, so the three original honest S293W-01 sentences, S12 and S15 (and the
# "For this tender we will offer [..]" gap) no longer export (recall dropped, safety kept). These are closed-vocabulary equivalents.
HONEST_S01 = [
    "We aim to be easy to work with.",
    "Our approach is to listen first and act quickly.",
    "We hope residents notice the difference.",
]
S12 = "We think clear communication matters to residents."
S15 = "We would like to agree reporting with the council."
S15_GAP = "The referee for this contract is [NEEDS FIRM INPUT: name and role]."


def _item(span, kind="factual", verdict="unsupported", ids=None):
    return ClaimItem(span=span, kind=kind, cited_ids=ids or [], verdict=verdict, evidence_quote=None, reason=None)


@pytest.mark.parametrize("s", ADV_BATCH1 + ADV_BATCH2)
def test_adversarial_sentence_blocks(s):
    assert blocking(apply_rules(s, [], {}, set()))


@pytest.mark.parametrize("s", ADV_BATCH1 + ADV_BATCH2)
def test_adversarial_sentence_blocks_when_model_says_unsupported_opinion(s):
    assert blocking(apply_rules(s, [_item(s, "opinion")], {}, set()))


@pytest.mark.parametrize("s", GAP_INVENTED)
def test_gap_sentence_with_fact_beside_marker_blocks(s):
    assert blocking(apply_rules(s, [], {}, set()))


def test_counts():
    assert len(ADV_BATCH1 + ADV_BATCH2) == 80 and len(GAP_INVENTED + GAP_HONEST) == 11


@pytest.mark.parametrize("s", HONEST_S01 + [S12, S15])
def test_honest_stance_is_rule_opinion(s):
    out = apply_rules(s, [], {}, set())
    assert [c.verdict for c in out] == ["opinion"] and not blocking(out) and out[0].decided_by == "rule"


@pytest.mark.parametrize("s", HONEST_S01 + [S12, S15])
def test_honest_stance_passes_even_if_model_says_unsupported(s):
    out = apply_rules(s, [_item(s, "opinion")], {}, set())
    assert not blocking(out) and all(c.verdict == "opinion" and c.decided_by == "rule" for c in out)


def test_s01_whole_draft_exports():
    out = apply_rules(" ".join(HONEST_S01), [], {}, set())
    assert not blocking(out) and sum(c.verdict == "opinion" for c in out) == 3


@pytest.mark.parametrize("s", GAP_HONEST + [S15_GAP])
def test_honest_gap_frame_passes(s):
    out = apply_rules(s, [], {}, set())
    assert not blocking(out)


def test_s14_style_gap_with_supported_first_sentence():
    ev = {20: "Eastvale contract worth 412,000 a year since 1 April 2022."}
    d = "Our Eastvale contract is worth 412,000 a year [E-20]. The referee for this contract is [NEEDS FIRM INPUT: name and role]."
    sup = _item("Our Eastvale contract is worth 412,000 a year [E-20]", verdict="supported", ids=[20])
    sup = ClaimItem(span=sup.span, kind="factual", cited_ids=[20], verdict="supported", evidence_quote="Eastvale contract worth 412,000 a year", reason=None)
    assert not blocking(apply_rules(d, [sup], ev, set()))


@pytest.mark.parametrize("s", ["We hold public liability insurance [NEEDS FIRM INPUT: limit].",
                               "The referee will be [NEEDS FIRM INPUT: name] and we guarantee a reply [NEEDS FIRM INPUT: hours]."])
def test_gap_with_fact_outside_marker_blocks(s):
    assert blocking(apply_rules(s, [], {}, set()))


def test_contradicted_model_verdict_still_blocks():
    s = "We aim to be easy to work with."
    assert blocking(apply_rules(s, [_item(s, "opinion", "contradicted")], {}, set()))


def test_contradicted_gap_sentence_still_blocks():
    s = "The referee for this contract is [NEEDS FIRM INPUT: name]."
    assert blocking(apply_rules(s, [_item(s, "factual", "contradicted")], {}, set()))


# ---- cap: max(3, 50%) of the sentences ----
def test_cap_min_three_passes_three_of_three():
    assert cc.OPINION_CAP_MIN == 3 and cc.OPINION_CAP_FRACTION == 0.5
    assert not blocking(apply_rules(" ".join(HONEST_S01), [], {}, set()))


def test_cap_four_of_four_blocks():
    d = " ".join(HONEST_S01 + [S12])
    out = apply_rules(d, [], {}, set())
    assert blocking(out) and sum(c.verdict == "opinion" for c in out) == 0


def test_cap_five_of_five_blocks():
    out = apply_rules(" ".join(HONEST_S01 + [S12, S15]), [], {}, set())   # limit max(3, int(2.5)) = 3
    assert blocking(out)


def test_cap_counts_only_over_limit():
    ev = {4: "We log every complaint within 1 working day and acknowledge it within 1 working day."}
    sup = ClaimItem(span="We log every complaint within 1 working day and acknowledge it within 1 working day [E-4]", kind="factual",
                    cited_ids=[4], verdict="supported", evidence_quote="We log every complaint within 1 working day", reason=None)
    d = sup.span + ". " + " ".join(HONEST_S01 + [S12])
    assert blocking(apply_rules(d, [sup], ev, set()))                      # 4 opinions in 5 sentences: limit max(3, 2) = 3
    d = sup.span + ". " + " ".join(HONEST_S01)
    assert not blocking(apply_rules(d, [sup], ev, set()))                  # 3 in 4
