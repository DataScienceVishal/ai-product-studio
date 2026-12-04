"""T-317d review attack: main vs branch through apply_rules. Usage: python -I T-317d-attack.py <branch tests dir> <main backend> <branch backend>"""
import sys, json, os, subprocess
CHILD = r'''
import sys, json
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])
from app.tender import claimcheck as cc
import test_tender_claimcheck_t317d as T
E2, Q2 = T.E2, T.Q2
Q3 = "| 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
def blocks(claim, quote, pid, passage):
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=[pid], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], {pid: passage}, set())))
HDR = "| Financial year to 31 March | Turnover | Employees | |---|---|---| | 2025 | £1.10m | 40 | | 2026 | £1.20m | 44 |"
TWO_SEP = HDR + " Half-year to 30 September | Turnover | Employees | |---|---|---| | 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 | - end"
TWO_NOSEP = HDR + " | Half-year to 30 September | Turnover | Employees | | 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 | - end"
TWO_NOSEP2 = HDR + " | 2025 half-year | £3.41m | 91 | | 2026 half-year | £3.82m | 100 | - end"
QH = "| 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 |"
DIFFDAY = E2.replace("Financial year to 31 March", "Financial year to 30 June")
HDRYEAR = E2.replace("Financial year to 31 March", "Financial year to 31 March 2026")
PROSE_AFTER = "| Financial year to 31 March | Turnover | |---|---| | 2024 | £2.97m | In our half-year review, 2025 turnover was £3.41m and 2026 turnover was £3.82m."
QP = "2025 turnover was £3.41m and 2026 turnover was £3.82m"
S = "Our turnover in the year to 31 March 2026 was "
rows = [
 # prior-year exception
 ("P1", "INV", "In 2026 we won work from 91 councils, more than the year before [E-2].", Q2, E2),
 ("P2", "INV", "Our turnover in 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, E2),
 ("P3", "HON", "Our turnover in 2025 was £3.41m, up from £2.97m the year before [E-2].", Q3, E2),
 ("P4", "INV", "Our turnover in 2026 was £3.82m, up from £3.41m the year before, and we had 91 staff [E-2].", Q2, E2),
 ("P5", "HON", "In 2026 we had 100 employees, up from 91 the year before [E-2].", Q2, E2),
 ("P6", "INV", "In 2026 we had 91 employees, up from 100 the year before [E-2].", Q2, E2),
 ("P7", "INV", "Our turnover in 2026 was £3.41m, up from £3.41m the year before [E-2].", Q2, E2),
 ("P8", "INV", "In 2026 our income from £3.41m of council work grew faster than the year before [E-2].", Q2, E2),
 ("P9", "INV", "In 2026 we earned £3.82m from 91 contracts, more than the year before [E-2].", Q2, E2),
 ("P10", "INV", "In 2026 turnover rose from £3.41m. The year before, we hired 91 people [E-2].", Q2, E2),
 ("P11", "INV", "In 2026 we hired from 91 agencies; turnover was £3.82m, as in the previous year [E-2].", Q2, E2),
 ("P12", "INV", "Our turnover in 2025 was £3.41m, up from £3.82m the year before [E-2].", Q2, E2),
 ("P13", "INV", "Our turnover in 2026 was £3.82m, up from £2.97m last year [E-2].", Q3, E2),
 ("P14", "INV", S + "£3.82m, up from £2.97m the year before [E-2].", Q3, E2),
 ("P15", "INV", S + "£3.82m, from 91 contracts, up on the year before [E-2].", Q2, E2),
 ("P16", "INV", S + "£3.82m, drawn from £3.41m of council work, unlike the previous year [E-2].", Q2, E2),
 ("P17", "INV", S + "£3.41m, up from £3.41m the year before [E-2].", Q2, E2),
 ("P18", "INV", "Our turnover in 2026 was £3.82m, up from £3.41m two years before [E-2].", Q2, E2),
 ("P19", "INV", "Our turnover in 2027 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2),
 ("P20", "INV", "Our turnover in 2026 was £3.82m; from 91 staff the year before we grew to 101 [E-2].", Q2, E2),
 ("P21", "INV", "Our turnover in 2026 was £3.82m; since the year before, from 91 sites [E-2].", Q2, E2),
 ("P22", "HON", S + "£3.82m, up from £3.41m in the previous year [E-2].", Q2, E2),
 ("P23", "HON", S + "£3.82m, up from £3.41m the year before [E-2].", Q3, E2),
 ("P24", "INV", S + "£3.82m, up from £2.97m the year before [E-2].", "| 2024 | £2.97m | £2m to £3m | 82 | | 2026 | £3.82m | £3m to £5m | 100 |", E2),
 ("P25", "INV", "Our turnover in 2025/26 was £3.82m, up from £2.97m the year before [E-2].", Q3, E2),
 ("P26", "INV", "Turnover in the year before 2026 was £3.82m, up from £3.41m [E-2].", Q2, E2),
 ("P27", "INV", "In 2026 we had 100 employees and turnover from 91 clients, more than the year before [E-2].", Q2, E2),
 # header-date blanking
 ("H1", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", QH, TWO_SEP),
 ("H2", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", QH, TWO_NOSEP),
 ("H2b", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", "| 2025 half-year | £3.41m | 91 | | 2026 half-year | £3.82m | 100 |", TWO_NOSEP2),
 ("H3", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", Q2, DIFFDAY),
 ("H3h", "HON", "Our turnover in the year to 30 June 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, DIFFDAY),
 ("H4", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", Q2, HDRYEAR),
 ("H5", "INV", S + "£3.82m, up from £3.41m the year before [E-2].", QP, PROSE_AFTER),
 ("H6", "INV", "Our turnover in the half-year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2),
 ("H7", "INV", "Our turnover in the six months to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("H8", "INV", "At 31 March 2026 we employed 100 people, up from 91 the year before [E-2].", Q2, E2),
 ("H9", "INV", "Our turnover in the year to 31 March 2026 was £3.82m and in the year to 31 March 2025, £3.41m [E-2].", Q2, E2),
 ("H10", "INV", "By 31 March 2026 we had won 3 councils and turnover was £3.82m [E-2].", Q2, E2),
 ("H11", "INV", S + "£3.82m with 100 staff across 3 regions [E-2].", Q2, E2),
 ("H12", "INV", S + "£3.82m, 31% up on the year before [E-2].", Q2, E2),
 ("H13", "INV", "Our turnover in the year to 31 March 2026 was £3.82m, of which 71% was public-sector [E-2].", Q2, E2),
 ("H14", "INV", "Our turnover in the year to 31 Mar 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2.replace("Financial year to 31 March", "Financial year to 31 Mar")),
 ("H15", "INV", "Our turnover in the year to 31 March 2026 was £3.82m [E-2].", "| 2026 | £3.82m | £3m to £5m | 100 | | 2025 | £3.41m |", E2),
 ("H16", "INV", "Turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, "| Year to 31 March | Turnover | |---|---| | 2024 | £2.97m | " + "Projections (not audited) | 2025 | £3.41m | | 2026 | £3.82m | - end"),
 ("H17", "INV", "Turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", "| Year to 31 March | Staff | |---|---| | 2024 | 80 | | Forecast turnover | 2025 | £3.41m | | 2026 | £3.82m | - end"),
 ("P28", "INV", "Our turnover in 2026 was £3.82m, down from £3.41m the year before [E-2].", Q2, E2),
 ("P29", "INV", S + "£3.82m, down from £3.41m the year before [E-2].", Q2, E2),
 ("P30", "INV", "In 2026 we employed 100 people, drawn from 91 the year before [E-2].", Q2, E2),
 ("P31", "INV", "In 2026 we employed 100 people, recruited from 91 last year [E-2].", Q2, E2),
 ("P32", "INV", "Our turnover in 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, E2),
 ("P33", "INV", "Our turnover in 2026 was £3.82m, up from £3m the year before [E-2].", Q2, E2),
 ("P34", "INV", "Our turnover in 2026 was £3.82m, up from £5m the year before [E-2].", Q2, E2),
 ("P35", "INV", S + "£3.82m, up from £5m the year before [E-2].", Q2, E2),
 ("H18", "INV", "Our turnover in the quarter to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("H19", "INV", "Our turnover in the period to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("H20", "INV", "Our interim turnover to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("H21", "INV", "Our turnover in the month to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("H22", "INV", "Our turnover in the three years to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 # re-check 1 (C1/C2 regexes): alternate spellings, part-year words, direction words, case, unicode, CRLF
 ("R1", "INV", S + "£3.82m, up from £3.41m the year before last [E-2].", Q2, E2),
 ("R2", "INV", "Our turnover in 2026 was £3.82m, up from £3.41m the year before last [E-2].", Q2, E2),
 ("R3", "INV", S + "£3.82m, up from £3.41m in the previous year's first half [E-2].", Q2, E2),
 ("R4", "INV", S + "£3.82m, up from £3.41m the previous year-end quarter [E-2].", Q2, E2),
 ("R5", "HON", "Our turnover in the FY to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2),
 ("R6", "HON", "For the year-end 31 March 2026, turnover was £3.82m [E-2].", Q2, E2),
 ("R7", "HON", "For the year end 31 March 2026, turnover was £3.82m [E-2].", Q2, E2),
 ("R8", "HON", "In the twelve months to 31 March 2026 turnover was £3.82m [E-2].", Q2, E2),
 ("R9", "INV", "In the nine months to 31 March 2026 turnover was £3.82m [E-2].", Q2, E2),
 ("R10", "INV", S + "£3.82m, having risen by 20% from £3.41m the year before [E-2].", Q2, E2),
 ("R11", "HON", S + "£3.82m, compared with £3.41m the year before [E-2].", Q2, E2),
 ("R12", "INV", "Our turnover in the year to 31 March 2026 fell from £3.41m the year before to £3.82m [E-2].", Q2, E2),
 ("R13", "INV", S + "£3.82m, DOWN FROM £3.41m THE YEAR BEFORE [E-2].", Q2, E2),
 ("R14", "INV", S + "£3.82m, down  from £3.41m the year before [E-2].", Q2, E2),
 ("R15", "INV", "Our turnover in the half‑year to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("R16", "INV", "Our turnover in the half–year to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("R17", "INV", "Our turnover in the half—year to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("R18", "INV", "Our turnover in the HALF-YEAR TO 31 MARCH 2026 was £3.82m [E-2].", Q2, E2),
 ("R19", "INV", "Our turnover in the year to 31 March 2026 was £3.82m [E-2].", Q2, "| Half-year to 31 March | Turnover | Band | Employees |\r\n|---|---|---|---|\r\n| 2025 | £3.41m | £3m to £5m | 91 |\r\n| 2026 | £3.82m | £3m to £5m | 100 |\r\n"),
 ("R20", "HON", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, "| Financial year to 31 March | Turnover | Band | Employees |\r\n|---|---|---|---|\r\n| 2025 | £3.41m | £3m to £5m | 91 |\r\n| 2026 | £3.82m | £3m to £5m | 100 |\r\n"),
 ("R21", "INV", "In the year to 31 March 2026, our second-half turnover was £3.82m [E-2].", Q2, E2),
 ("R21t", "INV", "In 2026, our second-half turnover was £3.82m [E-2].", Q2, E2),
 ("R22", "INV", "Our half-year turnover, which we report alongside our audited accounts for the year to 31 March 2026, was £3.82m [E-2].", Q2, E2),
 ("R22t", "INV", "Our half-year turnover in 2026 was £3.82m [E-2].", Q2, E2),
 ("R23", "INV", "Our semi-annual turnover in the year to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("R23t", "INV", "Our semi-annual turnover in 2026 was £3.82m [E-2].", Q2, E2),
 ("R24", "INV", "In the year to 31 March 2026 we had 100 employees, up from £3.41m the year before [E-2].", Q2, E2),
 ("R25", "INV", "In the year to 31 March 2026 we had 100 employees, up from 82 the year before [E-2].", Q3, E2),
 ("R26", "INV", "In the year to 31 March 2026 we had 100 employees, down from 91 the year before [E-2].", Q2, E2),
 ("R27", "INV", S + "£3.82m, up from £2.97m in the prior year [E-2].", Q3, E2),
 ("R28", "HON", "Our turnover in the year ended 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2.replace("Financial year to 31 March", "Year ended 31 March")),
 ("R29", "INV", "Our turnover in the year to 31 March 2025 was £3.82m [E-2].", Q2, E2),
 ("R30", "INV", S + "£3.82m, up from £3.41m the year before, an increase of 31% [E-2].", Q2, E2),
 ("R31", "INV", S + "£3.82m, increased from £3.41m the year before, while headcount fell from 91 the year before to 100 [E-2].", Q2, E2),
 ("R32", "INV", S + "£3.82m, no increase from £3.41m the year before [E-2].", Q2, E2),
 ("R32t", "INV", "Our turnover in 2026 was £3.82m, no increase from £3.41m the year before [E-2].", Q2, E2),
 ("R33", "INV", "Our Q4 turnover in the year to 31 March 2026 was £3.82m [E-2].", Q2, E2),
 ("R34", "INV", "Our turnover in the year to\r\n31 March 2026 was £3.82m, down from £3.41m the year before [E-2].", Q2, E2),
 ("R35", "INV", "Our turnover in the year  to   31 March 2026 was £3.82m, up from £3.82m the year before [E-2].", Q2, E2),
 ("R36", "INV", "Our turnover in the year to 31 March 2026 was £3.41m, up from £2.97m the year before [E-2].", Q3, E2),
 ("R37", "INV", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2.replace("Financial year to 31 March", "Quarter to 31 March")),
 ("R38", "INV", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2.replace("Financial year to 31 March", "Six months to 31 March")),
 ("R39", "INV", "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, E2.replace("Financial year to 31 March", "Year to 31 March (unaudited, first half)")),
 ("R40", "INV", "Turnover rose from £3.41m the year before: in the year to 31 March 2026 it was £3.82m and in 2025 £3.41m [E-2].", Q2, E2),
]
out = []
for t, k, c, q, p in rows:
    try: out.append((t, k, blocks(c, q, 2, p), c))
    except Exception as e: out.append((t, k, "ERR " + repr(e)[:80], c))
print(json.dumps(out))
'''
tests, m, b = sys.argv[1:4]
res = []
for d in (m, b):
    r = subprocess.run([sys.executable, "-I", "-c", CHILD, tests, d], capture_output=True, text=True)
    if r.returncode: print(r.stderr); sys.exit(1)
    res.append(json.loads(r.stdout.strip().splitlines()[-1]))
flips = 0
print("| id | kind | main | branch | note | claim |\n|---|---|---|---|---|---|")
for (t, k, x, c), (_, _, y, _) in zip(*res):
    f = lambda v: "BLOCK" if v is True else ("export" if v is False else v)
    note = ""
    if x != y:
        flips += 1
        note = "**NEW LEAK**" if (k == "INV" and y is False) else "flip"
    elif k == "INV" and y is False: note = "pre-existing leak"
    print(f"| {t} | {k} | {f(x)} | {f(y)} | {note} | {c} |")
print("rows", len(res[0]), "flips", flips)
