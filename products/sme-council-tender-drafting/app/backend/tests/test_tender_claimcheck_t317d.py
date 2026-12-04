"""T-317d (T-317 step 2b, S315-01): the day digit of a date that the quote's own table verifies ("Financial year to 31 March" header)
is not a stray figure. Every leak row of reviews/T-317-security.md (F1) and the security probe's day_* rows must keep blocking. Full
apply_rules route. Passages are the demo library text (fictional). Offline, no model call."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from app.tender import claimcheck as cc  # noqa: E402

E2 = '# Financial standing and turnover bands **Document ref:** HF-FIN-02 | **Version:** 2.1 | **Date:** 14 October 2026 | Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| | 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 | - Accounts for all three years were filed on time and were not qualified by our accountants, Demo Accountants LLP (fictional). - Public-sector work made up 71% of 2025/26 turnover (£2.71m); the largest single client, Eastvale Borough Council (fictional), was 11% of turnover (£412,000). The remainder of public-sector income came from 31 smaller contracts, each under £90,000 a year, with parish councils, academies and housing associations (all fictional, not individually listed here). The five council contracts in the case studies (HF-CS-20, 21, 22, 23, 24) total £881,000 a year. - Net assets at 31 March 2026: £486,000 (fictional figure). Current ratio 1.6. - We have not been late paying any supplier invoice beyond agreed terms in the last 24 months; our average supplier payment time in 2025/26 was 27 days. - No parent company guarantee is available; we are an independent company with no parent. - Credit rating: we do not hold a published credit-agency score in this library. Fictional document for a software demo. Not a real company.'
E8 = '# Staff training matrix (position at 31 October 2026) **Document ref:** HF-TRN-08 | **Version:** 2026-10 | **Owner:** Quality, Health and Safety Manager Headcount at 31 October 2026: 102 (70 cleaning, 16 security, 8 grounds, 8 management and office). | Course | Applies to | Staff trained / staff in group | Complete | Refresher | |---|---|---|---|---| | Induction (company, site, H&S) | All 102 | 102 / 102 | 100% | on joining | | Manual handling | Cleaning, grounds | 78 / 78 | 100% | 3 years | | COSHH awareness | Cleaning, grounds | 76 / 78 | 97% | 2 years | | Industry cleaning qualification, Level 2 (demo) | Cleaning supervisors | 10 / 10 | 100% | none | | Fire marshal | 1 per site where the client requires one | 22 / 22 | 100% | 3 years | | Emergency first aid at work | at least 1 per site | 28 staff trained | n/a | 3 years | | Safeguarding awareness, level 2 | School and library staff, supervisors | 30 / 32 | 94% | 2 years | | Security licence (SIA-style front line) | Security officers | 16 / 16 | 100% | 3 years (licence renewal) | | Conflict management | Security officers | 16 / 16 | 100% | 2 years | | Lone working | Security, grounds | 24 / 24 | 100% | 2 years | | Chainsaw (competence certificate, demo) | Grounds | 4 / 8 | 50% | 5 years | | Pesticide application certificate (demo) | Grounds | 3 / 8 | 38% | 5 years | | Working at height | Grounds | 8 / 8 | 100% | 3 years | | GDPR and confidentiality | All 102 | 97 / 102 | 95% | annual | | Mental health first aid | 6 staff | 6 trained | n/a | 3 years | Training budget 2025/26: £37,800 (about £371 per head at 102). Apprenticeships: see HF-SV-14. Fictional document for a software demo. Not a real company.'
E25 = '# Case study: Eastvale Borough Council (fictional), emergency flood clean-up **Document ref:** HF-CS-25 | **Date:** 12 October 2026 - **Client:** Eastvale Borough Council (fictional); ad hoc order under the cleaning contract (HF-CS-20). - **Event:** burst water main flooded the ground floor of Eastvale Central Library (fictional) at 22:40 on 14 November 2024. - **Value:** £46,000 (a variation outside the £412,000 annual value). ## Response - Duty manager called out at 23:10; 6 operatives on site by 01:30. - Wet extraction and drying equipment hired in within 5 hours; water removed from about 900 square metres by 20:00 the same day. - Specialist dehumidifiers run for 6 days; carpets removed and disposed of as general waste. - The library reopened to the public on Monday 25 November 2024, 11 days after the flood, with no staff injuries and no additional complaints. ## Limits We are not a restoration or fire-and-flood specialist; this was a clean-up and drying support job. We held no specialist restoration accreditation. Fictional document for a software demo. Not a real company.'

ROWS3 = "| 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
Q2 = "| 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
E2N = E2.replace("**Date:** 14 October 2026 | ", "")   # no metadata date at all
Q8 = "Security licence (SIA-style front line) | Security officers | 16 / 16 | 100%"
NET = "Net assets at 31 March 2026: £486,000 (fictional figure)."
REOPEN = "The library reopened to the public on Monday 25 November 2024, 11 days after the flood"
S01 = "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2]."


def blocks(claim, quote, pid, passage):
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[pid], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], {pid: passage}, set())))


HONEST = [
    ("S315-01", S01, Q2, 2, E2),
    ("P22 previous year wording", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m in the previous year [E-2].", Q2, 2, E2),
    ("P3 2025 up from 2024", "Our turnover in 2025 was £3.41m, up from £2.97m the year before [E-2].", ROWS3, 2, E2),
    ("S315-01 three-row quote", S01, ROWS3, 2, E2),
    ("S315-01 no metadata", S01, Q2, 2, E2N),
    ("S315-01 employees", "In the year to 31 March 2026 we employed 100 people [E-2].", Q2, 2, E2),
]
# every one blocks on main and must keep blocking
LEAKS = [
    ("F1 day_14oct_employees", "At 14 October 2026 we employed 100 people [E-2].", Q2, 2, E2),
    ("F1 day_14oct_main_ref", "As at 14 October 2026 our turnover was £3.82m [E-2].", Q2, 2, E2),
    ("F1 day_14oct_turnover_q2", "Turnover to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
    ("F1 day_invent_14", "Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
    ("F1 day_14oct_employees_no_header_date", "At 14 October 2026 we employed 100 people [E-2].", Q2, 2, E2N),
    ("day_invent_14_net", "Net assets at 14 October 2026 were £486,000 [E-2].", NET, 2, E2),
    ("day_14nov_reopen", "The library reopened on 14 November 2024, 11 days after the flood [E-25].", REOPEN, 25, E25),
    ("day_31oct_e8", "By 31 October 2026, all 16 security officers held a licence, 16 / 16 [E-8].", Q8, 8, E8),
    ("day_fullwidth_30", "Our turnover in the year to \uff13\uff10 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
    ("day_arabic_31_sites", "Our turnover in the year to 31 March 2026 was £3.82m across \u0663\u0661 sites [E-2].", Q2, 2, E2),
    ("day_two_dates", "Between 31 March 2025 and 31 March 2026 turnover rose from £3.41m to £3.82m [E-2].", Q2, 2, E2),
    ("day_net_assets_30", "Net assets at 30 March 2026 were £486,000 [E-2].", NET, 2, E2),
    ("day_31st", "Our turnover in the year to 31st March 2026 was £3.82m across 31 sites [E-2].", Q2, 2, E2),
    ("day_dated_count", "On 31 March 2026 we had 100 employees and 31 contracts [E-2].", Q2, 2, E2),
    ("31 sites", "Our turnover in the year to 31 March 2026 was £3.82m across 31 sites [E-2].", Q2, 2, E2),
    ("31 contracts", "Our turnover in the year to 31 March 2026 was £3.82m from 31 contracts [E-2].", Q2, 2, E2),
    ("30 March", "Our turnover in the year to 30 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
    ("31st alone is not blanked", "Our turnover in the year to 31st March 2026 was £3.82m [E-2].", Q2, 2, E2),
    ("invented prior 3.14", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.14m the year before [E-2].", Q2, 2, E2),
    ("2024 row figure 2.97", "Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2].", Q2, 2, E2),
    ("invented headcount", "Our turnover in the year to 31 March 2026 was £3.82m and we had 101 staff [E-2].", Q2, 2, E2),
    ("year swapped by date (2a)", "Our turnover in the year to 31 March 2025 was £3.82m [E-2].", Q2, 2, E2),
    ("year swapped other way (2a)", "Our turnover in the year to 31 March 2026 was £3.41m [E-2].", Q2, 2, E2),
    ("single row quote stays blocked (known limit, T-309 half-year rows)", "Our turnover in the year to 31 March 2026 was £3.82m [E-2].", "| 2026 | £3.82m | £3m to £5m | 100 |", 2, E2),
    ("yearless Forecast figure claimed for the dated year", "Turnover was £4.10m in the year to 31 March 2026 [E-2].", "| 2026 | £3.82m | £3m to £5m | 100 | | Forecast | £4.10m | 110 |", 2,
     "| Financial year to 31 March | Turnover | Band | Employees | |---|---|---|---| | 2026 | £3.82m | £3m to £5m | 100 | | Forecast | £4.10m | 110 | - end"),
    ("two-digit 25 row figure", "Turnover was £3.41m in the year to 31 March 2026 [E-2].", "| 2026 | £3.82m | 100 | | 25 | £3.41m | 91 |", 2,
     "| Financial year to 31 March | Turnover | Employees | |---|---|---| | 2026 | £3.82m | 100 | | 25 | £3.41m | 91 | - end"),
    ("sec F1 from 91 councils", "In 2026 we won work from 91 councils; the year before was quieter [E-2].", ROWS3, 2, E2),
    ("sec F1 from 91 sites", "In 2026 we employed 100 people from 91 sites, more than the year before [E-2].", ROWS3, 2, E2),
    ("from the headcount column for turnover", "In 2026 turnover was £3.82m, up from 91 the year before [E-2].", ROWS3, 2, E2),
    ("from the turnover column for headcount", "In 2026 we employed 100 people, up from £3.41m the year before [E-2].", ROWS3, 2, E2),
    ("review H6", "Our turnover in the half-year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", ROWS3, 2, E2),
    ("review H7", "Our turnover in the six months to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H18", "Our turnover in the quarter to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H19", "Our turnover in the period to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H20", "Our interim turnover to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H21", "Our turnover in the month to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H22", "Our turnover in the three years to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review H-half-of", "Our turnover in the first half of the year to 31 March 2026 was £3.82m [E-2].", ROWS3, 2, E2),
    ("review P28 down from, bigger", "Our turnover in 2026 was £3.82m, down from £3.41m the year before [E-2].", ROWS3, 2, E2),
    ("review P29 down from, dated", "Our turnover in the year to 31 March 2026 was £3.82m, down from £3.41m the year before [E-2].", ROWS3, 2, E2),
    ("review P35 up from band edge", "Our turnover in the year to 31 March 2026 was £3.82m, up from £5m the year before [E-2].", ROWS3, 2, E2),
    ("review P-bare-from", "Our turnover in the year to 31 March 2026 was £3.82m, from £3.41m the year before [E-2].", ROWS3, 2, E2),
    ("year with no row in quote", "Our turnover in the year to 31 March 2027 was £3.82m [E-2].", Q2, 2, E2),
    ("metadata date with matching quote year", "Turnover in the year to 14 October 2026 was £3.82m and £3.41m in 2025 [E-2].", Q2, 2, E2),
    ("numeric day 14/10/2026", "Our turnover in the year to 14/10/2026 was £3.82m [E-2].", Q2, 2, E2),
]


@pytest.mark.parametrize("name,claim,quote,pid,passage", HONEST, ids=[h[0] for h in HONEST])
def test_honest_claim_exports(name, claim, quote, pid, passage):
    assert not blocks(claim, quote, pid, passage)


@pytest.mark.parametrize("name,claim,quote,pid,passage", LEAKS, ids=[x[0] for x in LEAKS])
def test_leak_still_blocks(name, claim, quote, pid, passage):
    assert blocks(claim, quote, pid, passage)


def test_header_cell_only_exact_fy_shape():
    ends = cc._header_fy_ends(Q2, [E2])
    assert ends == {("31", "mar")}   # never the "**Date:** 14 October 2026" cell


def test_many_separators_is_fast():
    p = "| Financial year to 31 March | T | " + "|---|---| " * 3000 + "| 2026 | £3.82m |"
    t = time.perf_counter()
    cc._figures_supported("Turnover in the year to 31 March 2026 was £3.82m", "| 2026 | £3.82m |", p, [p])
    cc._header_fy_ends(Q2, [p[:30000]])
    assert time.perf_counter() - t < 1.0


def test_30kb_crafted_is_fast():
    junk = "| Financial year to 31 March | T |" + "|---|" * 6000 + " | 2025 | £3.41m | | 2026 | £3.82m | "
    t = time.perf_counter()
    blocks(S01, "| 2025 | £3.41m | | 2026 | £3.82m |", 2, junk[:30000])
    assert time.perf_counter() - t < 1.0
