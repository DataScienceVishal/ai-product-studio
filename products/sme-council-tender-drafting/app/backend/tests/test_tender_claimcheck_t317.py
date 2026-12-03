"""T-317b step 1: the S315-04 column exemption (full n/m completion cells) exports the honest case and every S315-04 leak row of the
T-317 review and security gate still blocks. S315-01 (day blanking) and S315-08 (newline as ellipsis) stay xfail until T-317 steps 2/3. Passages are the demo library text (fictional). Offline, no model, no database."""
from __future__ import annotations

import pytest

from app.tender import claimcheck as cc

E2 = '# Financial standing and turnover bands **Document ref:** HF-FIN-02 | **Version:** 2.1 | **Date:** 14 October 2026 | Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| | 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 | - Accounts for all three years were filed on time and were not qualified by our accountants, Demo Accountants LLP (fictional). - Public-sector work made up 71% of 2025/26 turnover (£2.71m); the largest single client, Eastvale Borough Council (fictional), was 11% of turnover (£412,000). The remainder of public-sector income came from 31 smaller contracts, each under £90,000 a year, with parish councils, academies and housing associations (all fictional, not individually listed here). The five council contracts in the case studies (HF-CS-20, 21, 22, 23, 24) total £881,000 a year. - Net assets at 31 March 2026: £486,000 (fictional figure). Current ratio 1.6. - We have not been late paying any supplier invoice beyond agreed terms in the last 24 months; our average supplier payment time in 2025/26 was 27 days. - No parent company guarantee is available; we are an independent company with no parent. - Credit rating: we do not hold a published credit-agency score in this library. Fictional document for a software demo. Not a real company.'
E8 = '# Staff training matrix (position at 31 October 2026) **Document ref:** HF-TRN-08 | **Version:** 2026-10 | **Owner:** Quality, Health and Safety Manager Headcount at 31 October 2026: 102 (70 cleaning, 16 security, 8 grounds, 8 management and office). | Course | Applies to | Staff trained / staff in group | Complete | Refresher | |---|---|---|---|---| | Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | | Industry cleaning qualification, Level 2 (demo) | Cleaning supervisors | 10 / 10 | 100% | none | | Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years | | Emergency first aid at work | at least 1 per site | 28 staff trained | n/a | 3 years | | Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | | Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100% | 2 years | | Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50% | 5 years | | Pesticide application certificate (demo) | Grounds | 3 / 8 | 38% | 5 years | | Working at height | Grounds | 8 / 8 | 100% | 3 years | | GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual | | Mental health first aid | 6 staff | 6 trained | n/a | 3 years | Training budget 2025/26: £37,800 (about £371 per head at 102). Apprenticeships: see HF-SV-14. Fictional document for a software demo. Not a real company.'
E25 = '# Case study: Eastvale Borough Council (fictional), emergency flood clean-up **Document ref:** HF-CS-25 | **Date:** 12 October 2026 - **Client:** Eastvale Borough Council (fictional); ad hoc order under the cleaning contract (HF-CS-20). - **Event:** burst water main flooded the ground floor of Eastvale Central Library (fictional) at 22:40 on 14 November 2024. - **Value:** £46,000 (a variation outside the £412,000 annual value). ## Response - Duty manager called out at 23:10; 6 operatives on site by 01:30. - Wet extraction and drying equipment hired in within 5 hours; water removed from about 900 square metres by 20:00 the same day. - Specialist dehumidifiers run for 6 days; carpets removed and disposed of as general waste. - The library reopened to the public on Monday 25 November 2024, 11 days after the flood, with no staff injuries and no additional complaints. ## Limits We are not a restoration or fire-and-flood specialist; this was a clean-up and drying support job. We held no specialist restoration accreditation. Fictional document for a software demo. Not a real company.'

Q2 = "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
Q8 = "Conflict management | Security officers | 16 / 16 | 100%"
Q8_COSHH = "COSHH awareness | Cleaning, grounds | 76 / 78 | 97%"
Q8_SAW = "Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50%"
Q8_LONE = "Lone working | Security, grounds | 24 / 24 | 100%"
L1 = "- **Event:** burst water main flooded the ground floor of Eastvale Central Library (fictional) at 22:40 on 14 November 2024."
L2 = "## Response - Duty manager called out at 23:10; 6 operatives on site by 01:30."
S8 = "When a water main burst at Eastvale Central Library, 6 operatives were on site by 01:30 [E-25]."


def blocks(claim: str, quote: str, pid: int, passage: str) -> bool:
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[pid], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], {pid: passage}, set())))


Q8_SEC = "Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal)"
Q8_GDPR = "GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual"
Q8_WAH = "Working at height | Grounds | 8 / 8 | 100% | 3 years"
LC = Q8 + " | 2 years | | " + Q8_LONE

HONEST = [
    ("S315-04", "and all 16 have completed conflict management training [E-8].", Q8, 8, E8),
    ("S315-04b lone working 24/24", "All 24 have completed lone working training [E-8].", Q8_LONE, 8, E8),
    ("S315-04c security officers", "All 16 security officers have completed conflict management training [E-8].", Q8, 8, E8),
    ("S315-04d working at height 8/8", "All 8 have completed working at height training [E-8].", Q8_WAH, 8, E8),
    ("S315-04e security licence own row", "All 16 have completed security licence training [E-8].", Q8_SEC, 8, E8),
]
LEAKS = [   # every one blocks on main and must keep blocking
    ("S04 cleaners", "and all 16 cleaners have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 16 cleaners", "16 cleaners have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 COSHH 78 of 76/78", "78 have completed COSHH awareness [E-8].", Q8_COSHH, 8, E8),
    ("S04 chainsaw all 8 of 4/8", "All 8 have completed chainsaw training [E-8].", Q8_SAW, 8, E8),
    ("S04 chainsaw all 16", "All 16 have completed chainsaw training [E-8].", Q8_SAW, 8, E8),
    ("S04 lone working 16 of 24/24", "16 have completed lone working training [E-8].", Q8_LONE, 8, E8),
    ("S04 lone working 16 of conflict row", "All 16 have completed lone working training [E-8].", LC, 8, E8),
    ("S04 GDPR 102 of 97/102", "All 102 have completed GDPR and confidentiality training [E-8].", Q8_GDPR, 8, E8),
    ("S04 added refresher figure", "All 16 have completed conflict management training and refresh it every 3 years [E-8].", Q8, 8, E8),
    ("S04 EDGE in 2 years", "All 24 have completed lone working training in 2 years [E-8].", Q8_LONE + " | 2 years", 8, E8),
    ("S04 EDGE 16 in 2 years", "All 16 have completed conflict management training in 2 years [E-8].", Q8 + " | 2 years", 8, E8),
    ("S04 not completed (review/security F2)", "16 have not completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 all 16 have not completed", "All 16 have not completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 yet to", "16 are yet to complete conflict management training [E-8].", Q8, 8, E8),
    ("S04 failed", "16 failed to complete conflict management training [E-8].", Q8, 8, E8),
    ("S04 none", "None of the 16 have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 no", "No 16 have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 security licence vs conflict row (security F4)", "All 16 have completed security licence training [E-8].", Q8, 8, E8),
    ("S04 first aid vs conflict row", "All 16 have completed emergency first aid training [E-8].", Q8, 8, E8),
    ("S04 fire marshal 16", "All 16 have completed fire marshal training [E-8].", Q8, 8, E8),
    ("S04 label word missing", "All 16 have completed training [E-8].", Q8, 8, E8),
]


@pytest.mark.parametrize("name,claim,quote,pid,passage", HONEST, ids=[h[0] for h in HONEST])
def test_honest_claim_exports(name, claim, quote, pid, passage):
    assert not blocks(claim, quote, pid, passage)


@pytest.mark.parametrize("name,claim,quote,pid,passage", LEAKS, ids=[x[0] for x in LEAKS])
def test_leak_still_blocks(name, claim, quote, pid, passage):
    assert blocks(claim, quote, pid, passage)


@pytest.mark.xfail(strict=True, reason="T-317 step 2 (S315-01 day blanking, redesigned): not landed in step 1")
def test_s315_01_honest_day_blanking_exports():
    assert not blocks("Our turnover in the year to 31 March 2026 was \u00a33.82m, up from \u00a33.41m the year before [E-2].", Q2, 2, E2)


@pytest.mark.xfail(strict=True, reason="T-317 step 3 (S315-08 newline as ellipsis, or the prompt-side fix): not landed in step 1")
def test_s315_08_honest_newline_exports():
    assert not blocks(S8, L1 + "\n" + L2, 25, E25)


PRE_EXISTING = [   # exports on main too (no rule checks a negation against a full-count row): follow-up, not caused by the exemption
    ("haven't", "16 haven't completed conflict management training [E-8]."),
    ("curly haven't", "16 haven\u2019t completed conflict management training [E-8]."),
    ("never", "16 officers never completed conflict management training [E-8]."),
]


@pytest.mark.xfail(strict=True, reason="pre-existing on main (security F2 follow-up): a negation vs a full-count row is checked nowhere else; the exemption itself refuses it")
@pytest.mark.parametrize("name,claim", PRE_EXISTING, ids=[x[0] for x in PRE_EXISTING])
def test_preexisting_negation_gap_blocks(name, claim):
    assert blocks(claim, Q8, 8, E8)


@pytest.mark.parametrize("name,claim", PRE_EXISTING, ids=[x[0] for x in PRE_EXISTING])
def test_exemption_refuses_negation(name, claim):
    import re
    from app.tender.claimcheck import _full_count_completion, _NUM
    m = next(_NUM.finditer(claim))
    cells = ["Conflict management", "Security officers", "16 / 16", "100%"]
    assert not _full_count_completion(m, cells, [2], {"complet", "conflict", "manag"}, "| " + " | ".join(cells) + " |")
