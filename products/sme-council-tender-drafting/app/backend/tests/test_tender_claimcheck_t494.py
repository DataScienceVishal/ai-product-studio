"""T-494 slice 1: credential-clause leaks (assessment words, B Corp, EL, DPS, register words, bare possession) and honest recoveries."""
import pytest

from app.tender.claimcheck import blocking
from tests.test_tender_claimcheck_t292b import _iso

LEAKS = ["and we are reassessed", "and we are appraised", "and we are evaluated", "and we are benchmarked", "and we are scored",
         "and we are monitored", "and we are reviewed", "and we are preassessed", "and we are pre-assessed", "and we are BCorp",
         "and we are a B Corporation", "and we are a B Corp", "and we have EL", "and we are shortlisted", "and we are on the DPS",
         "on the register", "on the roster"]
POSSESS = ["and we have a fleet", "and we have our own depot", "and we run a fleet", "and we lease a depot", "and we have 12 vans",
           "and we have two depots", "and we leased an office", "and we also have a warehouse", "and we has a fleet"]
# credential word elsewhere in a run that holds a scaffold phrase
GUARDS = ["as listed below and we are accredited", "under the framework we are approved", "and we are permitted as permitted",
          "where permitted and we are insured", "tried and tested and we are certified", "this framework and we are on the framework",
          "passed to us and we passed audit", "as time permits and we are listed", "listed above and we are insured"]
# review re-check 1: claims built AROUND a recovery phrase (the phrase is only recovered when it is the whole run)
AROUND = ["and we are on this framework", "and we are already on this framework", ", and we are on this framework", "and are on this Framework",
          "and we are a supplier under the framework", "and we were appointed to this framework", "and we secured this framework",
          "and we are contracted under the framework", "and we qualify under the framework", "and named under the framework",
          "and appointed under the framework", "and we deliver under the framework", "and we work under the framework",
          "and we are under the framework", "this framework agreement", "under the framework agreement", "this framework's supplier",
          "and we are listed above", "and are listed above", "and the contract passed to us", "and the work was passed to us",
          "and are tried and tested", "all tried and tested", "and we trade where permitted"]
# re-check 2 R1: a scaffold phrase after a semicolon must not vouch for the short subject run before it
SEMI = ["and we are appointed; under the framework", "and we are a supplier; under the framework", "and we are on; this framework",
        ", appointed; this framework", "and our vans are; tried and tested", "and we are; listed above", "and we trade; where permitted",
        "and we are; as listed below", "and we are; as listed above", "and we are; passed to us", "and we are; passed to the council",
        "and we trade; as permitted", "and we work; as time permits", "and we trade; where the weather permits"]
# re-check 3: framework phrases are not scaffolding at all (framework membership is a credential claim)
FRAMEWORK = ["and, this framework", "; under the framework", "under the framework", "this framework", "and this framework", "As Under The Framework"]
FULL = ["We are a supplier [E-1] under the framework.", "We are on the council approved list [E-1] under the framework.",
        "We hold ISO 9001 [E-1]; this framework."]
HONEST_SCAFFOLD = ["as we have said", "as we have shown", "we have set out", "run by the council", "we have no comment",
                   "and we have a look", "have a say"]
RECOVER = ["as listed below", "as listed above", "listed above", "passed to us", "passed to the council", "where permitted", "as permitted",
           "as time permits", "and as listed below", ", where permitted", "and tried and tested", "and, as listed below", "; where permitted", "where the weather permits", "tried and tested",
           "as  listed\nbelow"]


@pytest.mark.parametrize("tail", LEAKS + POSSESS + GUARDS + AROUND + SEMI + FRAMEWORK)
def test_must_block(tail):
    assert blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


@pytest.mark.parametrize("tail", HONEST_SCAFFOLD + RECOVER)
def test_must_export(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


@pytest.mark.parametrize("draft", FULL)
def test_framework_after_citation_blocks(draft):
    assert blocking(_iso(draft, span=draft.split(" [E-1]")[0] + " [E-1]"))


def test_capital_and_lead_recovers_only_a_bare_phrase():
    assert not blocking(_iso("We hold ISO 9001 [E-1] And as listed below."))
    assert blocking(_iso("We hold ISO 9001 [E-1] And we are accredited as listed below."))


# ---- T-494b: the short-run decision is an ALLOWLIST (review T-494 re-check 3, follow-ups 3 to 6) ----
_PREFIXED = ["reinspected", "retested", "recertified", "reaccredited", "reapproved", "revetted", "reaudited", "revalidated", "reverified",
             "reevaluated", "reappraised", "rescored", "selfassessed", "self-assessed", "re-certified", "preapproved"]
FOLLOWUP3 = [f"and we are {w}" for w in _PREFIXED]
FOLLOWUP4 = ["have the fleet", "and we have thirteen vans", "and we have forty depots", "and we have several depots", "and we have many vans",
             "and we have both depots", "and we have dual depots", "and we have vans", "and we've a fleet", "and we have got a fleet",
             "and we keep a fleet", "and we maintain a fleet", "and we use a fleet", "and we hire a fleet", "and we possess a fleet",
             "and we have a​fleet", "and we have a look-alike fleet", "and we have a say-so fleet"]
FOLLOWUP5 = ["on a register", "on their register", "on the list", "on the panel", "on the rota", "and we are on the list"]
RECHECK2 = ["and we are on the DPS list", "and we have EL cover", "and we are on the roster"]
# R1: incumbency, council relationship / endorsement, undated validity
R1_LEAKS = ["and we run the service", "and we run services", "and we run it for the council", "and we run this for the council",
            "and we work for the council", "and we work with the council", "and we are trusted by the council", "and we are council trusted",
            "as the council's trusted", "and we have the council's support", "with council support", "and we have council experience",
            "with council experience", "and we support the council", "and it is valid", "and our policy is valid", "and the policy is valid",
            "valid again", "renewal is due", "renewal agreed", "and it expires later"]


@pytest.mark.parametrize("tail", FOLLOWUP3 + FOLLOWUP4 + FOLLOWUP5 + RECHECK2 + R1_LEAKS)
def test_t494b_allowlist_blocks(tail):
    assert blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))
    assert blocking(_iso(f"We hold ISO 9001 [E-1]; {tail}."))
    assert blocking(_iso(f"We hold ISO 9001 [E-1], {tail}."))


# honest scaffolds: every content word is a scaffold or opinion word
SCAFFOLD_OK = ["as set out", "see appendix B", "as shown below", "as described", "as detailed above",
               "(see appendix B)", "as summarised overleaf", "see the following", "as noted", "for example", "details are attached",
               "(source: appendix B)", "and we explain this below", "which helps the council", "and we are happy to help", "in our experience",
               "this matters to us", "(see our policy)", "run by the council", "as directed by the council", "as instructed",
               "as per the council's request", "as the council requires", "in accordance with the brief"]


@pytest.mark.parametrize("tail", SCAFFOLD_OK)
def test_t494b_scaffold_exports(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


def test_t494b_allowlist_never_holds_credential_possession_words():
    from app.tender import claimcheck as cc
    assert not (cc.SCAFFOLD_ALLOW & cc.OPINION_NEVER)
    assert not [w for w in cc.SCAFFOLD_ALLOW if cc._CRED_CLAUSE.fullmatch(w)]
    for w in "fleet vans depot register list panel rota insured certified have own carry keep run runs line".split():
        assert w not in cc.SCAFFOLD_ALLOW, w
