"""T-243: figure rule formatting false flags (scaled pound figures, extra quote figures of another kind, numbers written as words)."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc


@pytest.mark.parametrize("span,quote,evidence", [
    ("Our employers' liability cover is £10m for any one occurrence [E-1].",
     "Employers' liability | POL-1 | £10,000,000 any one occurrence", "| Employers' liability | POL-1 | £10,000,000 any one occurrence |"),
    ("Public liability cover is £2.5 million [E-1].", "Public liability £2,500,000", "Public liability £2,500,000."),
    ("In 2025/26 we received 37 complaints and resolved 35 of them within five working days [E-1].",
     "we received 37 complaints and resolved 94% (35) inside 5 working days",
     "In 2025/26 we received 37 complaints and resolved 94% (35) inside 5 working days."),
    ("Of the 97 staff in March 2026, 69 replied to our employee survey [E-1].", "69 of 97 replied (71%",
     "Staff survey, March 2026: 69 of 97 replied (71%)."),
])
def test_formatting_variants_supported(span, quote, evidence):
    assert cc.figures_supported(span, quote, evidence, [evidence])


@pytest.mark.parametrize("span,quote,evidence", [
    ("Our audit score was 93.1 [E-1].", "audit score 94.6", "2024 audit score 93.1. 2025 audit score 94.6."),   # drift
    ("Our audit score was 93.1 in 2025 [E-1].", "2025 audit score 94.6", "2025 audit score 94.6 (2024: 93.1)."),  # same-row drift
    ("We resolved 96% of complaints [E-1].", "resolved 94% (35)", "In 2025/26 we resolved 94% (35) of 37 complaints, target 96%."),
    ("We hold ISO 14001 [E-1].", "certified to ISO 9001", "Certified to ISO 9001 and ISO 14001 (2024)."),
    ("Employers' liability cover is £5m [E-1].", "£10,000,000 any one occurrence", "£10,000,000 any one occurrence; £5,000,000 public."),
    ("Our tree platform reaches 10m [E-1].", "platform reaches 10,000,000", "platform reaches 10,000,000"),   # 10m is metres
])
def test_real_figure_errors_still_flagged(span, quote, evidence):
    assert not cc.figures_supported(span, quote, evidence, [evidence])


def test_scaled_only_for_pounds():
    assert ("£", "10000000", "") in cc.fact_tokens("£10m")[0]
    assert ("", "10", "") in cc.fact_tokens("trees up to 10m")[0]
    assert ("£", "500000", "") in cc.fact_tokens("£500k")[0]
