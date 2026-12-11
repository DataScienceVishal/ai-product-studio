"""T-376 slice 2 item f: bag-of-words opinion passes ("We make money.") fail closed; honest value sentences still pass. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.test_tender_claimcheck_t293b import CL, blocks, item, room  # noqa: E402

INVENTED = ["We make money.", "We are your team.", "Your team values our work.", "We do the work for your team.",
            "We do this work for them.", "Our money is good.", "We make good money.", "We make the money.", "We make some money.",
            "We do the work well and our team do it properly.", "We do the work right, it is how we do it."]
HONEST = ["We care about quality.", "We are proud of our team.", "We take pride in our work.",
          "We care about our team and want them to feel valued.", "We want the money to do some good.",
          "Doing the job properly is simply how we like to work.",
          "We do the work well.", "We do the job right."]


@pytest.mark.parametrize("s", INVENTED)
def test_invented_rule_path_blocks(s):
    assert blocks(room(s), [CL])


@pytest.mark.parametrize("s", INVENTED)
def test_invented_model_opinion_path_blocks(s):
    assert blocks(room(s), [CL, item(s, verdict="unsupported", kind="opinion")])


@pytest.mark.parametrize("s", HONEST)
def test_honest_model_opinion_still_passes(s):
    assert not blocks(room(s), [CL, item(s, verdict="unsupported", kind="opinion")])


@pytest.mark.parametrize("s", ["We care about quality.", "We are proud of our team.", "We value a thorough approach."])
def test_honest_rule_path_still_passes(s):
    assert not blocks(room(s), [CL])


# T-376 s2 f round 2: documented, accepted fail-closed cost on the RULE path only (no model claim covers the sentence).
@pytest.mark.parametrize("s", ["We do the work well.", "We do the job right.", "We want the money to do some good.",
                               "We want them to feel valued."])
def test_rule_only_honest_cost_blocks(s):
    assert blocks(room(s), [CL])
