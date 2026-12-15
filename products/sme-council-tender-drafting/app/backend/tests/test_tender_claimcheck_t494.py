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
HONEST_SCAFFOLD = ["as we have said", "as we have shown", "we have set out", "run by the council", "we have no comment",
                   "and we have a look", "have a say"]
RECOVER = ["as listed below", "as listed above", "listed above", "passed to us", "passed to the council", "where permitted", "as permitted",
           "as time permits", "where the weather permits", "tried and tested", "under the framework", "this framework",
           "as  listed\nbelow"]


@pytest.mark.parametrize("tail", LEAKS + POSSESS + GUARDS)
def test_must_block(tail):
    assert blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))


@pytest.mark.parametrize("tail", HONEST_SCAFFOLD + RECOVER)
def test_must_export(tail):
    assert not blocking(_iso(f"We hold ISO 9001 [E-1] {tail}."))
