"""T-376 slice 2 item f: bag-of-words opinion passes ("We make money.") fail closed; honest value sentences still pass. Offline."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tests.test_tender_claimcheck_t293b import CL, blocks, item, room  # noqa: E402

INVENTED = ["We make money.", "We are your team.", "Your team values our work.", "We do the work for your team.",
            "We do this work for them.", "Our money is good.", "We make good money."]
HONEST = ["We care about quality.", "We are proud of our team.", "We take pride in our work.",
          "We care about our team and want them to feel valued.", "We want the money to do some good.",
          "Doing the job properly is simply how we like to work."]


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
