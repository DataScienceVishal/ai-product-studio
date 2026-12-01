"""T-280: pins the invariants `_post_cite_tail`'s skip rule relies on (T-278 review suggestions 1-3). Offline; invented examples."""
from __future__ import annotations

import re

import pytest

from app.tender import claimcheck as cc
from tests.test_tender_claimcheck_t271b import run

_CLAIMED = "Our staff are trained to BICSc standards"


@pytest.mark.parametrize("tail", [
    " [E-1]; x [E-2] (y [E-3]; ten weeks).",
    " [E-1]; x [E-2] (y [E-3]; ten months).",
    " [E-1]; x [E-2] (y [E-3]; two years).",
    " [E-1] (x [E-2]; y [E-3] (ten weeks)).",
])
def test_nested_alternation_with_a_late_commitment_blocks(tail):
    assert cc.blocking(run(_CLAIMED + tail)), tail


def _vl_strong_units() -> list[str]:
    m = re.search(r"\[\\s\\u2010\\u2011-\]\+\(\?:([^)]*)\)s\?\\b$", cc._VL_STRONG.pattern)
    assert m, cc._VL_STRONG.pattern[-80:]
    return m.group(1).split("|")


def test_head_verbless_covers_every_vl_strong_unit():
    units = _vl_strong_units()
    assert {"hour", "week", "month", "year"} <= set(units), units
    for u in units:
        for form in (u, u + "s"):
            assert cc._HEAD_VERBLESS.search(f"ten {form}"), form
            assert cc._HEAD_VERBLESS.search(f"2 {form}"), form
