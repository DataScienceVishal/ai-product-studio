"""T-317: three honest false flags of T-315 (S315-01, S315-04, S315-08) now export through apply_rules, and every leak case the
T-316b diagnosis named still blocks. Passages are the demo library text (fictional). Offline, no model, no database."""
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


HONEST = [
    ("S315-01", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
    ("S315-04", "and all 16 have completed conflict management training [E-8].", Q8, 8, E8),
    ("S315-04b", "All 24 have completed lone working training [E-8].", Q8_LONE, 8, E8),
    ("S315-08", S8, L1 + "\n" + L2, 25, E25),
    ("S315-08 ellipsis", S8, L1 + " ... " + L2, 25, E25),
]
LEAKS = [   # every one blocks on main and must keep blocking
    ("S01 day digit reused as a count", "Our turnover in the year to 31 March 2026 was £3.82m across 31 sites [E-2].", Q2, 2, E2),
    ("S01 31 staff", "Our turnover in the year to 31 March 2026 was £3.82m with 31 staff [E-2].", Q2, 2, E2),
    ("S01 wrong day", "Our turnover in the year to 30 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
    ("S01 invented prior figure", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.14m the year before [E-2].", Q2, 2, E2),
    ("S01 other-row (2024) figure", "Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2].", Q2, 2, E2),
    ("S01 invented headcount", "Our turnover in the year to 31 March 2026 was £3.82m and we had 101 staff [E-2].", Q2, 2, E2),
    ("S01 swapped FY by date", "Our turnover in the year to 31 March 2025 was £3.82m [E-2].", Q2, 2, E2),
    ("S01 yearless row figure for a dated year", "Turnover was £3.82m in the year to 31 March 2024 [E-2].",
     "| 2024 | £2.97m | 82 | | Forecast | £3.82m | 97 |", 2,
     "| Financial year to 31 March | Turnover | Employees | |---|---|---| | 2024 | £2.97m | 82 | | Forecast | £3.82m | 97 |"),
    ("S04 cleaners", "and all 16 cleaners have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 16 cleaners", "16 cleaners have completed conflict management training [E-8].", Q8, 8, E8),
    ("S04 COSHH 78 of 76/78", "78 have completed COSHH awareness [E-8].", Q8_COSHH, 8, E8),
    ("S04 chainsaw all 8 of 4/8", "All 8 have completed chainsaw training [E-8].", Q8_SAW, 8, E8),
    ("S04 chainsaw all 16", "All 16 have completed chainsaw training [E-8].", Q8_SAW, 8, E8),
    ("S04 lone working 16 of 24/24", "16 have completed lone working training [E-8].", Q8_LONE, 8, E8),
    ("S04 added refresher figure", "All 16 have completed conflict management training and refresh it every 3 years [E-8].", Q8, 8, E8),
    ("S08 lines in the wrong order", S8, L2 + "\n" + L1, 25, E25),
    ("S08 invented second line", S8, L1 + "\n- Duty manager called out at 23:10; 9 operatives on site by 01:30.", 25, E25),
    ("S08 real line plus fabricated tail", S8, L1 + "\n" + L2 + " and the council paid in full.", 25, E25),
    ("S08 short digit-only line is still checked", "6 operatives were on site by 01:30 [E-25].",
     "Duty manager called out at 23:10\n99 operatives\n6 operatives on site by 01:30.", 25, E25),
    ("S08 figure of line 1 absent from the lines", "6 operatives were on site by 22:40 at Eastvale Central Library [E-25].",
     "burst water main flooded the ground floor of Eastvale Central Library\n6 operatives on site by 01:30.", 25, E25),
]


@pytest.mark.parametrize("name,claim,quote,pid,passage", HONEST, ids=[h[0] for h in HONEST])
def test_honest_claim_exports(name, claim, quote, pid, passage):
    assert not blocks(claim, quote, pid, passage)


@pytest.mark.parametrize("name,claim,quote,pid,passage", LEAKS, ids=[x[0] for x in LEAKS])
def test_leak_still_blocks(name, claim, quote, pid, passage):
    assert blocks(claim, quote, pid, passage)


def test_quote_fragments_newline_is_an_implicit_ellipsis():
    f = cc.quote_fragments("alpha beta gamma delta\nepsilon zeta eta theta")
    assert f == ["alpha beta gamma delta", "epsilon zeta eta theta"]
    assert cc.quote_in("alpha beta gamma delta\nepsilon zeta eta theta", "alpha beta gamma delta SKIPPED epsilon zeta eta theta")
    assert not cc.quote_in("epsilon zeta eta theta\nalpha beta gamma delta", "alpha beta gamma delta SKIPPED epsilon zeta eta theta")


def test_quote_fragments_short_lines_without_digits_stay_one_fragment():
    assert cc.quote_fragments("Total spend\nfor year") == ["total spend for year"]
    assert len(cc.quote_fragments("one line of words\nat")) == 1


def test_quote_fragments_ellipsis_unchanged():
    assert cc.quote_fragments("alpha beta gamma ... delta epsilon zeta") == ["alpha beta gamma", "delta epsilon zeta"]


@pytest.mark.xfail(strict=True, reason="T-317 follow-up (pre-existing on main): a two-row quote lets 'turnover in 2025' take the 2026 row's figure")
def test_followup_swapped_fy_with_two_row_quote_blocks():
    assert blocks("Our turnover in 2025 was £3.82m [E-2].", Q2, 2, E2)


@pytest.mark.xfail(strict=True, reason="T-317 EDGE (diagnosis): '2 years' is the refresher period, not a completion window; no figure is invented")
def test_edge_refresher_period_read_as_completion_window():
    assert blocks("All 24 have completed lone working training in 2 years [E-8].", Q8_LONE + " | 2 years", 8, E8)


@pytest.mark.xfail(strict=True, reason="T-317 follow-up (same on main with an ellipsis): a figure of one fragment is not bound to the clause it belongs to")
@pytest.mark.parametrize("sep", ["\n", " ... "])
def test_followup_figure_from_other_fragment_is_not_bound(sep):
    assert blocks("6 operatives were on site by 22:40 at Eastvale Central Library [E-25].", L1 + sep + L2, 25, E25)
