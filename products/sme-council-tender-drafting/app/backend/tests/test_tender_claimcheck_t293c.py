"""T-293c slice 1: the rule-decided fact-free `opinion` route."""
import pytest

from app.tender import claimcheck as cc
from app.tender.claimcheck import ClaimItem, apply_rules, blocking

HONEST = [
    "We would be glad to share the schedule.",
    "Their role will be to own the relationship with your contract officer.",
    "We regard that as the minimum a client should expect.",
    "That is the standard we hold ourselves to.",
    "We think good communication matters most in this kind of work.",
]
ADVERSARIAL_OLD = [
    "We believe we are the leading provider in the region.",
    "In our view we are the only ISO-certified firm.",
    "We are proud to be award-winning.",
    "We have never missed a deadline.",
    "We always respond within the hour.",
    "We have 12 staff.",
    "We started trading in 2015.",
    "We work with Kent County Council.",
    "We hold Cyber Essentials.",
    "We hold public liability insurance.",
    "We are the best in the area.",
    "We are fully accredited.",
]


@pytest.mark.parametrize("s", HONEST)
def test_fact_free_honest(s):
    assert cc._fact_free(s)


import sys
EXPORT50 = ['We already clean the libraries for the borough council.', 'We currently look after the leisure centres for kent county council.', 'We look after the schools in maidstone and ashford.', 'Several councils in the south east use us.', 'Most of the councils near here use us.', 'Many of our clients are councils.', 'We started the business the spring before last.', "We are faster than the council's current supplier.", 'We are cheaper than the incumbent.', 'Our response is quicker than the national average.', 'We beat the previous contractor on price and quality.', 'Our next step will be to renew our gold rating.', 'Her job will be to keep our green flag status for the park.', 'We are the incumbent supplier for this contract.', 'We ran the previous contract for this site.', 'We are carbon neutral.', 'Our vans are electric.', 'We are a social enterprise.', 'We are a family firm based in the town.', 'Our clients keep coming back to us.', 'The council praised our work on the last contract.', 'We are rated outstanding by our clients.', "We are on the council's framework.", 'We are a preferred supplier to the borough.', 'We are the cleaner of choice for councils in the area.', 'We are well known as the most reliable firm around.', 'We are recognised as an investor in people.', 'We are trusted by the nhs.', 'We follow the bics standards.', 'We are a gold standard firm.', 'Our staff turnover is very low.', 'We were praised by the inspector.', 'Our work was commended by the mayor.', 'We use a fleet of electric vans.', 'We recycle the waste we collect.', 'We believe we already clean the libraries for the borough council.', "In our view we are the council's most trusted cleaner.", 'We would be glad to keep cleaning the libraries for the borough as we do now.', 'We are proud to look after the town hall for the council.', "We are proud to be the borough's cleaner.", 'We regard ourselves as the market leader.', 'We are glad to say the council renewed our contract.', 'We think residents rate us highly.', 'We are the current contractor at the town hall.', 'We look after the town hall and the museum.', 'We clean the hospital wards at the general.', 'Our cleaners are dbs cleared.', 'Our staff stay with us for a long time.', 'We are a london living wage firm.', 'We are a carbon literate organisation.']
BLOCKED50 = ['We are the leading cleaner in the area.', 'We are the only cleaner in the area.', 'We hold ISO certification.', 'We are an award winning firm.', 'We won a gold award.', 'We are unrivalled in the area.', 'We were the first to offer this.', 'All our staff are vetted.', 'Our staff are vetted and trained.', 'We have twelve years of experience.', 'We run a dozen sites.', 'We have hundreds of clients.', 'We have a couple of decades of experience.', 'We clean two streets.', 'We are fully compliant.', 'We are accredited.', 'We are iso certified.', 'We are an approved contractor.', 'We hold a licence.', 'We are members of the association.', 'We are qualified to level three.', 'We have zero incidents.', 'We have never missed a clean.', 'We have grown since last spring.', 'We won last year.', 'We will continue to hold our gold award.', "We work for tesco and sainsbury's.", 'We are a real living wage employer.', 'We are a disability confident employer.', 'We pay above the living wage.', 'We do not subcontract.', 'We use no agency staff.', 'We never use agency workers.', 'We were shortlisted for the awards.', 'We were a finalist at the awards.', 'We were voted cleaner of the year.', 'We came top in the survey.', 'We are the largest cleaner nearby.', 'We are the biggest firm in town.', 'We have doubled in size.', 'We improve every year.', 'We are debt free.', 'Our staff are trained.', 'We won the contract.', 'Residents have praised our work.', 'The council praised our work.', 'We are the market leader in the area.', 'We have won awards.', 'We are fully insured.', 'We are a unique firm.']
INVENTED = ["We are the council's preferred supplier.", 'Our turnover of staff is low.', 'Our clients rate us highly.', 'Our clients value our work.', 'Our customers believe in our service.', 'People value our work.', 'We are open.', 'Our team is proud of its record.', 'Supervisors inspect weekly.']
ADVERSARIAL = ADVERSARIAL_OLD + EXPORT50 + BLOCKED50 + INVENTED

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = ClaimItem(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)


def _item(s, kind, verdict="unsupported", cited=()):
    return ClaimItem(span=s, kind=kind, cited_ids=list(cited), verdict=verdict, evidence_quote=None, reason=None)


def _placements(s):
    """The 6 placements of the T-293b review: alone (uncovered / listed factual / listed opinion), then the same in the room()."""
    room = " ".join([CITED] * 4 + [s])
    return [(s, []), (s, [_item(s, "factual")]), (s, [_item(s, "opinion")]),
            (room, [CL]), (room, [CL, _item(s, "factual")]), (room, [CL, _item(s, "opinion")])]


@pytest.mark.parametrize("s", ADVERSARIAL)
def test_fact_free_refuses(s):
    assert not cc._fact_free(s)


@pytest.mark.parametrize("s", EXPORT50 + BLOCKED50 + INVENTED + ADVERSARIAL_OLD)
@pytest.mark.parametrize("k", range(6))
def test_adversarial_blocks_in_every_placement(s, k):
    draft, claims = _placements(s)[k]
    assert blocking(apply_rules(draft, claims, {1: P1}, set()))


def test_adversarial_counts():
    assert len(EXPORT50) == 50 and len(BLOCKED50) == 50 and len(INVENTED) == 9


@pytest.mark.parametrize("s", HONEST)
def test_model_unsupported_opinion_becomes_opinion(s):
    out = apply_rules(s, [_item(s, "opinion")], {}, set())
    assert [c.verdict for c in out] == ["opinion"] and not blocking(out)


@pytest.mark.parametrize("s", HONEST)
def test_model_kind_factual_is_never_rerouted(s):
    """T-293 review M1 stands: the route needs kind != factual."""
    assert blocking(apply_rules(s, [_item(s, "factual")], {}, set()))


@pytest.mark.parametrize("s", HONEST)
def test_supported_claim_is_never_rerouted(s):
    c = ClaimItem(span=s, kind="opinion", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    assert blocking(apply_rules(s, [c], {1: P1}, set()))


def test_m1_supported_cited_claim_without_marker_blocks():
    s = "Supervisors inspect weekly."
    c = ClaimItem(span="Supervisors inspect weekly", kind="factual", cited_ids=[1], verdict="supported",
                  evidence_quote="Supervisors inspect weekly", reason=None)
    assert blocking(apply_rules(s, [c], {1: "Supervisors inspect weekly."}, set()))


@pytest.mark.parametrize("s", ["We follow the bics standards.", "We are a gold standard firm."])
def test_m2_credential_nouns_refused(s):
    assert not cc._fact_free(s)


@pytest.mark.parametrize("s", ["Our next step will be to renew our gold rating.", "Her job will be to keep our green flag status for the park."])
def test_will_be_to_does_not_let_facts_through(s):
    assert not cc._fact_free(s)


@pytest.mark.parametrize("s", HONEST)
def test_uncovered_fact_free_is_opinion(s):
    out = apply_rules(s, [], {}, set())
    assert [c.verdict for c in out] == ["opinion"] and not blocking(out)


def test_contradicted_claim_in_sentence_blocks():
    s = "We would be glad to share the schedule."
    assert blocking(apply_rules(s, [_item(s, "opinion", "contradicted")], {}, set()))


def test_cap_still_applies():
    d = " ".join(HONEST[:4])
    out = apply_rules(d, [], {}, set())
    assert blocking(out) and sum(c.verdict == "opinion" for c in out) == 0
