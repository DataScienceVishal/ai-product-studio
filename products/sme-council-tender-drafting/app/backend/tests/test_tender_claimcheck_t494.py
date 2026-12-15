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
