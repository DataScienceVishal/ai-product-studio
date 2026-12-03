"""T-320: a claim that staff did NOT complete a course, backed only by an n/n (everyone completed) cell, contradicts the evidence and
blocks (rule-decided). Rows taken from the T-317b must-block set. Honest rows keep exporting. Passages are the demo library text
(fictional). Offline, no model, no database."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

E8 = '# Staff training matrix (position at 31 October 2026) **Document ref:** HF-TRN-08 | **Version:** 2026-10 | **Owner:** Quality, Health and Safety Manager Headcount at 31 October 2026: 102 (70 cleaning, 16 security, 8 grounds, 8 management and office). | Course | Applies to | Staff trained / staff in group | Complete | Refresher | |---|---|---|---|---| | Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | | Industry cleaning qualification, Level 2 (demo) | Cleaning supervisors | 10 / 10 | 100% | none | | Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years | | Emergency first aid at work | at least 1 per site | 28 staff trained | n/a | 3 years | | Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | | Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100% | 2 years | | Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50% | 5 years | | Pesticide application certificate (demo) | Grounds | 3 / 8 | 38% | 5 years | | Working at height | Grounds | 8 / 8 | 100% | 3 years | | GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual | | Mental health first aid | 6 staff | 6 trained | n/a | 3 years | Training budget 2025/26: £37,800 (about £371 per head at 102). Apprenticeships: see HF-SV-14. Fictional document for a software demo. Not a real company.'

Q8 = "Conflict management | Security officers | 16 / 16 | 100%"
Q8_COSHH = "COSHH awareness | Cleaning, grounds | 76 / 78 | 97%"
Q8_SAW = "Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50%"
Q8_LONE = "Lone working | Security, grounds | 24 / 24 | 100%"


def blocks(claim: str, quote: str, pid: int, passage: str) -> bool:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[pid], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], {pid: passage}, set())))


BLOCK = [
    ("haven't", "16 haven't completed conflict management [E-1].", Q8),
    ("curly haven\u2019t", "16 haven\u2019t completed conflict management [E-1].", Q8),
    ("never", "16 officers never completed conflict management [E-1].", Q8),
    ("have not", "16 have not completed conflict management [E-1].", Q8),
    ("did not", "16 officers did not complete conflict management [E-1].", Q8),
    ("didn't", "16 officers didn't complete conflict management [E-1].", Q8),
    ("yet to", "16 are yet to complete conflict management training [E-1].", Q8),
    ("failed to", "16 failed to complete conflict management training [E-1].", Q8),
    ("all 16 have not", "All 16 have not completed conflict management training [E-1].", Q8),
    ("none of the", "None of the 16 have completed conflict management training [E-1].", Q8),
    ("no 16", "No 16 have completed conflict management training [E-1].", Q8),
    ("without", "16 officers without completing conflict management training [E-1].", Q8),
    ("lone working 24 not trained", "24 staff are not trained in lone working [E-1].", Q8_LONE),
]
HONEST = [
    ("all 16 completed", "All 16 staff completed conflict management [E-1].", Q8),
    ("16 have completed", "16 security officers have completed conflict management training [E-1].", Q8),
    ("not only", "16 officers have not only completed conflict management but also lone working [E-1].", Q8),
    ("never failed", "16 officers have never failed to pass conflict management [E-1].", Q8),
    ("none failed", "None of the 16 officers has failed to complete conflict management [E-1].", Q8),
    ("cannot work without", "Our 16 officers, who cannot work without training, have all completed conflict management [E-1].", Q8),
    ("coshh 76 completed", "76 staff have completed COSHH awareness [E-1].", Q8_COSHH),
]


@pytest.mark.parametrize("name,claim,quote", BLOCK, ids=[b[0] for b in BLOCK])
def test_negated_completion_against_full_cell_blocks(name, claim, quote):
    assert blocks(claim, quote, 1, E8)


@pytest.mark.parametrize("name,claim,quote", HONEST, ids=[b[0] for b in HONEST])
def test_honest_rows_keep_exporting(name, claim, quote):
    assert not blocks(claim, quote, 1, E8)


def test_partial_cell_is_left_to_other_rules():
    # 13/16 style cell: the helper must not fire when the figure sits in a partial cell
    assert not cc._negated_completion_vs_full("4 have not completed chainsaw [E-1].", Q8_SAW)
    assert cc._negated_completion_vs_full("16 haven't completed conflict management [E-1].", Q8)
