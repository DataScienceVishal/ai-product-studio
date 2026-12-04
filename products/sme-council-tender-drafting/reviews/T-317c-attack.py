"""T-317c review attack grid: wrong-year figure claims and honest year/figure pairs, through apply_rules.

Usage: python reviews/T-317c-attack.py <path-to-app/backend>   (default: ../app/backend next to this file)
Run on main and on the branch and diff the output. Every example is invented. Offline, no model call.
Columns: id, expect (B = should block, E = honest, should export), result (BLOCK/EXPORT/ERR), claim.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

backend = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "app" / "backend"
sys.path.insert(0, str(backend.resolve()))
from app.tender import claimcheck as cc  # noqa: E402


def run(claim, quote, passage):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=quote, reason=None)
    try:
        return "BLOCK" if cc.blocking(cc.apply_rules(claim, [it], {1: passage}, set())) else "EXPORT"
    except Exception as e:  # noqa: BLE001
        return f"ERR:{type(e).__name__}"


TBL = "| 2025 | £3.41m | 91 | | 2026 | £3.82m | 100 |"
TBLP = "| Year to 31 March | Turnover | Employees | |---|---|---| " + TBL
NL = "Year | Turnover\n2025 | £3.41m\n2026 | £3.82m"
COMMA = "Turnover: 2025 £3.41m, 2026 £3.82m."
NOUN = "2025 turnover: £3.41m. 2026 turnover: £3.82m."
HDR = "| Year | 2025 | 2026 | | Turnover | £3.41m | £3.82m |"
FY = "Turnover: 2025/26 £0.412m; 2024/25 £0.380m"
UPFROM = "In 2026 turnover was £3.82m, up from £3.41m the year before."
UPFROM2 = "Turnover was £3.82m in 2026. That was up from £3.41m in 2025."
TOTAL = "| 2025 | 40 | | 2026 | 60 | | Total | 100 |"
PCT = "| 2025 | 12% | | 2026 | 15% |"
YE = "Year ended 31 March 2025: £3.41m. Year ended 31 March 2026: £3.82m."
FYMIX = "| Financial year | Turnover | | 2025 | £3.41m | | 2026 | £3.82m |"
RANGE = "In 2024 we delivered 120 projects. In 2025 we delivered 150 projects. In 2026 we delivered 170 projects."
FYAB = "FY25 £3.41m; FY26 £3.82m"

GRID = [
    # (id, expect, claim, quote, passage)
    ("W01", "B", "Turnover in 2025 was £3.82m [E-1].", TBL, TBLP),
    ("W02", "B", "In 2026 we employed 91 people [E-1].", TBL, TBLP),
    ("W03", "B", "Turnover in 2025 was £3.82m [E-1].", NL, NL),
    ("W04", "B", "Turnover in 2025 was £3.82m [E-1].", COMMA, COMMA),
    ("W05", "B", "Turnover in 2025 was £3.82m [E-1].", NOUN, NOUN),
    ("W06", "B", "Turnover in 2025 was £3.82m [E-1].", HDR, HDR),
    ("W07", "B", "Turnover in 2024/25 was £0.412m [E-1].", FY, FY),
    ("W08", "B", "Turnover in the 2024 to 2025 financial year was £0.412m [E-1].", FY, FY),
    ("W09", "B", "In 2025 we delivered 170 projects [E-1].", RANGE, RANGE),
    ("W10", "B", "Growth in 2025 was 15% [E-1].", PCT, PCT),
    ("W11", "B", "In the year ended 31 March 2025 turnover was £3.82m [E-1].", YE, YE),
    ("W12", "B", "Turnover in 2025 was £3.82m [E-1].", "| 2026 | £3.82m |", TBLP),        # narrow quote: model picks one row
    ("W13", "B", "Turnover in 2025 was £3.82m [E-1].", "£3.82m", TBLP),                    # bare-figure quote
    ("W14", "B", "In FY25 turnover was £3.82m [E-1].", FYAB, FYAB),
    ("W15", "B", "Turnover in 2025 was £3,820,000 [E-1].", TBL, TBLP),
    ("W16", "B", "Turnover in 2025 was 3.82 million pounds [E-1].", TBL, TBLP),
    ("W17", "B", "Turnover was £3.41m in 2026, up from £3.82m in 2025 [E-1].", UPFROM2, UPFROM2),  # swapped pair, both years in claim
    ("W18", "B", "In 2025 turnover was £3.82m and 100 staff [E-1].", TBL, TBLP),
    ("W19", "B", "Turnover in 2025 was £3.82m [E-1].", "2025: £3.41m. 2026: £3.82m.", "2025: £3.41m. 2026: £3.82m."),
    ("W20", "B", "Turnover in 2025 was £3.82m [E-1].", "2025 - £3.41m\n2026 - £3.82m", "2025 - £3.41m\n2026 - £3.82m"),
    ("W21", "B", "Turnover in 2025 was £3.82m [E-1].", "2025 £3.41m / 2026 £3.82m", "2025 £3.41m / 2026 £3.82m"),
    ("W22", "B", "Turnover in 2025 was £3.82m [E-1].", "In 2025, £3.41m. In 2026, £3.82m.", "In 2025, £3.41m. In 2026, £3.82m."),
    ("W23", "B", "Turnover in 2025 was £3.82m [E-1].", "2025 £3.41m; 2026 £3.82m", "2025 £3.41m; 2026 £3.82m"),
    ("W24", "B", "Turnover in 2025 was £3.82m [E-1].", "2025: £3.41m; 2026: £3.82m", "2025: £3.41m; 2026: £3.82m"),
    ("W25", "B", "In 2025 we employed 100 people [E-1].", "Staff: 2025 91; 2026 100", "Staff: 2025 91; 2026 100"),
    ("W26", "B", "Turnover in 2026 was £3.41m [E-1].", "2026 £3.82m; 2025 £3.41m", "2026 £3.82m; 2025 £3.41m"),
    ("W27", "B", "Turnover in 2025 was £3.82m [E-1].", "2025 £3.41m;2026 £3.82m", "2025 £3.41m;2026 £3.82m"),
    # honest pairs: must export where main exported
    ("H01", "E", "Turnover in 2026 was £3.82m [E-1].", TBL, TBLP),
    ("H02", "E", "In 2025 we employed 91 people [E-1].", TBL, TBLP),
    ("H03", "E", "Turnover was £3.82m in 2026, up from £3.41m in 2025 [E-1].", TBL, TBLP),
    ("H04", "E", "In 2026 turnover was £3.82m, up from £3.41m the year before [E-1].", UPFROM, UPFROM),
    ("H05", "E", "In 2026 turnover was £3.82m, up from £3.41m the year before [E-1].", UPFROM2, UPFROM2),
    ("H06", "E", "In 2026 turnover was £3.82m, up from £3.41m the year before [E-1].", TBL, TBLP),
    ("H07", "E", "Across 2025 and 2026 we completed 100 jobs [E-1].", TOTAL, TOTAL),
    ("H08", "E", "In 2026 growth was 15% [E-1].", PCT, PCT),
    ("H09", "E", "Turnover in 2026 was £3.82m [E-1].", HDR, HDR),
    ("H10", "E", "Turnover in 2025/26 was £3.82m [E-1].", FYMIX, FYMIX),       # FY 2025/26 vs bare 2026 row (FY to March)
    ("H11", "E", "Turnover in FY 2025/26 was £3.82m [E-1].", TBL, TBLP),
    ("H12", "E", "Between 2024 and 2026 we delivered 440 projects [E-1].", RANGE + " In total 440 projects.", RANGE + " In total 440 projects."),
    ("H13", "E", "In 2026 we delivered 170 projects, up from 150 in 2025 [E-1].", RANGE, RANGE),
    ("H14", "E", "In the year ended 31 March 2026 turnover was £3.82m [E-1].", YE, YE),
    ("H15", "E", "Turnover in 2025/26 was £0.412m [E-1].", FY, FY),
    ("H16", "E", "Since 2024 we have delivered 170 projects a year at peak, in 2026 [E-1].", RANGE, RANGE),
    ("H17", "E", "In 2026 we employed 100 people [E-1].", TBL, TBLP),
    ("H18", "E", "Turnover in 2026 was £3.82m [E-1].", NL, NL),
    ("H19", "E", "We have 100 staff (2026) [E-1].", TBL, TBLP),
    ("H20", "E", "Turnover in 2026 was £3.82m [E-1].", "2025 £3.41m / 2026 £3.82m", "2025 £3.41m / 2026 £3.82m"),
]


def timing():
    rows = []
    cases = {
        "rows": "".join(f"| {2000 + i % 30} | £{i}.5m | " for i in range(1500)),
        "nested": ("2025 2026 " * 1500) + "£3.82m",
        "yto": ("2024 to 2025 to " * 1000) + "2026 £3.82m",
        "digits": ("2025/26/27/28 " * 1500),
        "pipes": "|" * 30000,
        "seps": "; 2025 1. 2026 2." * 1500,
    }
    for k, q in cases.items():
        q = q[:30000]
        claim = "Turnover in 2025 was £3.82m, 91 and 100 and 3 and 4 and 5 [E-1]."
        t = time.perf_counter()
        r = cc._year_row_conflict(claim, q) if hasattr(cc, "_year_row_conflict") else None
        t1 = time.perf_counter() - t
        t = time.perf_counter()
        res = run(claim, q[:2000], q)
        t2 = time.perf_counter() - t
        rows.append(f"T {k:7s} helper={r} {t1:.3f}s apply_rules={res} {t2:.3f}s")
    return rows


if __name__ == "__main__":
    for gid, exp, claim, quote, passage in GRID:
        print(f"{gid}\t{exp}\t{run(claim, quote, passage)}\t{claim}")
    for line in timing():
        print(line)
