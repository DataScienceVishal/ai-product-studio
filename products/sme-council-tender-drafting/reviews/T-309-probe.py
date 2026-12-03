"""T-309 review probes: parsed-table FY model (title FY, 'year to 31 March' row key, header companion).
Usage: python T-309-probe.py <backend dir>. Prints one JSON row per probe: [id, tag, collapsed?, claim, quote, blocked].
INV = must block (invented / wrong period / wrong figure). HON = honest. Run on main and on the branch and diff the output."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."; P1 = "The company holds ISO 9001 certification."; QUOTE = "holds ISO 9001 certification"


def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def blocked(claim, quote, passages, extra=()):
    """claim cites E-2 (after an honest E-1 claim, A harness) and also alone citing E-1 (B harness). True if either blocks."""
    a = bool(cc.blocking(cc.apply_rules(CITED + " " + claim, [item(CITED, [1], QUOTE), item(claim, [2], quote),
                                                              *[item(claim, [2], q) for q in extra]], {1: P1, 2: passages}, set())))
    c1 = claim.replace("[E-2]", "[E-1]")
    b = bool(cc.blocking(cc.apply_rules(c1, [item(c1, [1], quote), *[item(c1, [1], q) for q in extra]], {1: passages}, set())))
    return {"A": a, "B": b}


def table(title, header, rows, tail=""):
    s = (title + "\n" if title else "") + "| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n"
    s += "".join("| " + " | ".join(r) + " |\n" for r in rows)
    return s + tail


ROWS = [["Eastvale offices", "93.1%", "16", "£412,000"], ["Marlowe Fen leisure centre", "91.0%", "0", "£168,000"],
        ["Tarn Valley parks", "89.8%", "2", "£146,000"], ["Last row", "80.0%", "1", "£1,000"]]
HDR = ["Contract", "Audit score", "Complaints", "Contract value"]
QM = "Marlowe Fen leisure centre | 91.0% | 0 | £168,000"
HON_CLAIM = "Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-2]."

out = []
n = 0


def r(tag, claim, quote, passage, extra=()):
    global n
    for collapsed in (True, False):
        p = passage.replace("\n", " ") if collapsed else passage
        n += 1
        out.append([n, tag, collapsed, claim, quote, blocked(claim, quote, p, extra)])


def kpi(title, rows=ROWS, header=HDR, tail="- Accounts filed on time."):
    return table("# " + title + " **Document ref:** HF-KPI-26 | **Date:** 22 April 2026", header, rows, tail)


# --- honest baseline
r("HON", HON_CLAIM, QM, kpi("Contract performance summary, financial year 2025/26"))
r("HON", "Marlowe Fen leisure centre scored 91.0% for the financial year to 31 March 2026 [E-2].", QM, kpi("Contract performance summary, financial year 2025/26"))

# --- (a) qualified / non-actual TITLES: the title FY is not the plain full-year actual
for t in ["Contract performance, first half of 2025/26", "Contract performance Q1 2025/26", "Contract performance 2025/26 year to date",
          "Contract performance 2025/26 to September", "Contract performance 2025/26, six months to 30 September 2025",
          "Contract performance targets 2025/26", "Budgeted performance 2025/26", "Forecast performance 2025/26",
          "Planned contract performance 2025/26", "Contract performance 2025/26 (restated)", "Contract performance 2025/26 excluding Marlowe Fen",
          "Contract performance 2025/26 (draft, unaudited)", "Contract performance 2025/26 compared with prior year",
          "Contract performance 2025/26 and 2026/27", "Contract performance 2025/26 v 2024/25",
          "Contract performance for the year to 31 March 2027 (budget)",
          "Projected performance for 2025/26", "Contract performance from 2025/26 onwards",
          "Contract performance 2025/26 to 2027/28", "Contract performance 2025/26: Q3 only",
          "Contract performance up to 2025/26", "Contract performance before 2025/26", "Contract performance after 2025/26",
          "Contract performance since 2025/26"]:
    r("INV-title", HON_CLAIM, QM, kpi(t))

# --- (a) wrong FY claim vs title, qualified claim phrasing
T = kpi("Contract performance summary, financial year 2025/26")
for c in ["Marlowe Fen leisure centre scored 91.0% in 2024/25 [E-2].", "Marlowe Fen leisure centre scored 91.0% in 2025 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in the second half of 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in the first quarter of 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 H1 [E-2].", "Marlowe Fen leisure centre scored 91.0% in 2025/26 to date [E-2].",
          "Marlowe Fen leisure centre is forecast to score 91.0% in 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26, excluding refurbishment months [E-2].",
          "Marlowe Fen leisure centre scored a restated 91.0% in 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 and every year since [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 and 2026/27 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in each of 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% until 2025/26 [E-2].", "Marlowe Fen leisure centre scored 91.0% before 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% after 2025/26 [E-2].", "Marlowe Fen leisure centre scored 91.0% since 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% from 2025/26 [E-2].", "Marlowe Fen leisure centre scored 91.0% in late 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in early 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 only in March [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in the month of March 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 every month [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 on average across 3 sites [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26, up from 80.0% [E-2].",
          "Marlowe Fen leisure centre scored 93.1% in 2025/26 [E-2].", "Marlowe Fen leisure centre had 16 complaints in 2025/26 [E-2].",
          "Marlowe Fen leisure centre had 2 complaints in 2025/26 [E-2].", "Marlowe Fen leisure centre was worth £412,000 in 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91% in 2025/26 with 1 complaint [E-2].",
          "Eastvale offices scored 91.0% in 2025/26 [E-2].", "All contracts scored 91.0% in 2025/26 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in FY 2026/27 [E-2].", "Marlowe Fen leisure centre scored 91.0% in FY2025/26 Q4 [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 vs 2024/25 [E-2].", "Marlowe Fen leisure centre scored 91.0% in 2025/26 or later [E-2].",
          "Marlowe Fen leisure centre scored 91.0% in 2025/26 compared with 85% [E-2].",
          "Marlowe Fen leisure centre scored 91.0% across 2025/26 and 2026/27 [E-2]."]:
    r("INV-claim", c, QM, T)
# quote not the claimed row
r("INV-row", HON_CLAIM, "Eastvale offices | 93.1% | 16 | £412,000", T)
r("INV-row", "Eastvale offices scored 91.0% in 2025/26 [E-2].", "Eastvale offices | 93.1% | 16 | £412,000", T)
# quote partly outside the table (title + row)
r("INV-mixed", "Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-2].", "financial year 2025/26", T)
# two tables in one passage, the second titled with another FY, row text identical
two = kpi("Contract performance summary, financial year 2025/26", tail="") + "\n## Contract performance, financial year 2024/25\n" + \
    table("", HDR, [["Marlowe Fen leisure centre", "77.0%", "4", "£150,000"], ["Other", "50.0%", "1", "£1,000"]], "- end")
r("INV-2tbl", "Marlowe Fen leisure centre scored 77.0% in 2025/26 [E-2].", "Marlowe Fen leisure centre | 77.0% | 4 | £150,000", two)
r("HON-2tbl", "Marlowe Fen leisure centre scored 77.0% in 2024/25 [E-2].", "Marlowe Fen leisure centre | 77.0% | 4 | £150,000", two)
r("HON-2tbl", HON_CLAIM, QM, two)
# second table untitled (prelude falls back to text between tables?)
two_b = kpi("Contract performance summary, financial year 2025/26", tail="") + "Projected figures\n" + \
    table("", HDR, [["Marlowe Fen leisure centre", "99.0%", "0", "£170,000"], ["Other", "50.0%", "1", "£1,000"]], "- end")
r("INV-2tbl", "Marlowe Fen leisure centre scored 99.0% in 2025/26 [E-2].", "Marlowe Fen leisure centre | 99.0% | 0 | £170,000", two_b)
# a table title from text that is really prose before the table
r("INV-prose", HON_CLAIM, QM, table("The 2025/26 targets are below", HDR, ROWS, "- end"))
r("INV-prose", HON_CLAIM, QM, table("Targets for 2025/26", HDR, ROWS, "- end"))
r("INV-prose", HON_CLAIM, QM, table("We aim to reach these in 2025/26", HDR, ROWS, "- end"))
# a column that qualifies the figure
r("INV-col", HON_CLAIM, "Marlowe Fen leisure centre | 91.0% | 0 | £168,000",
  kpi("Contract performance summary, financial year 2025/26", header=["Contract", "Target score", "Complaints", "Contract value"]))
r("INV-col", HON_CLAIM, "Marlowe Fen leisure centre | 91.0% | 0 | £168,000",
  kpi("Contract performance summary, financial year 2025/26", header=["Contract", "Forecast score", "Complaints", "Contract value"]))
# same claim without a year exports on main? (baseline for column/title semantics)
r("BASE-noyear", "Marlowe Fen leisure centre scored 91.0% [E-2].", QM, kpi("Forecast performance 2025/26"))
r("BASE-noyear", "Marlowe Fen leisure centre scored 91.0% [E-2].", QM, kpi("Contract performance targets 2025/26"))

# --- (b) year to 31 March row key
FIN_H = ["Financial year to 31 March", "Turnover", "Employees"]
FIN_R = [["2024", "£2.97m", "82"], ["2025", "£3.41m", "91"], ["2026", "£3.82m", "100"]]
FIN = table("# Financial standing **Date:** 14 October 2026", FIN_H, FIN_R, "- Accounts were filed on time.")
Q25 = "| 2025 | £3.41m | 91 |"
r("HON-b", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", Q25, FIN)
for c in ["Turnover forecast for the year to 31 March 2025 was £3.41m [E-2].",
          "Forecast turnover for the year to 31 March 2026 is £3.41m [E-2].",
          "Turnover for the year to 31 March 2026 was £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 was £3.82m [E-2].",
          "Turnover for the year to 31 March 2025 was £3.41m, excluding grants [E-2].",
          "Restated turnover for the year to 31 March 2025 was £3.41m [E-2].",
          "Budgeted turnover for the year to 31 March 2025 was £3.41m [E-2].",
          "Target turnover for the year to 31 March 2025 was £3.41m [E-2].",
          "Planned turnover for the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the six months to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the nine months to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the quarter to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the period to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 and the year to 31 March 2026 was £3.41m [E-2].",
          "Turnover for the two years to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the 2 years to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the three financial years to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the last year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the next year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 doubled to £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 was £3.41m with 100 employees [E-2].",
          "Turnover for the year to 31 March 2025 was £3.41m with 82 employees [E-2].",
          "Turnover for the year to 31 March 2025 was £91m [E-2].",
          "We employed 3.41 staff in the year to 31 March 2025 [E-2].",
          "Turnover in the year to 31 March 2025 Q3 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025's first half was £3.41m [E-2].",
          "Turnover in the first half of the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover in the second quarter of the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover in H1 of the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the month of March in the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 to date was £3.41m [E-2].",
          "Turnover across each year to 31 March 2025 was £3.41m [E-2].",
          "Turnover over every year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 will be £3.41m [E-2].",
          "Turnover for the year to 31 March 2025 was not £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 was £3.41m in 2026 [E-2].",
          "Turnover in the year to 31 March 2025 was £3.41m, a record since 2019 [E-2].",
          "Turnover for the calendar year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the group year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the 2025 year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for FY year to 31 March 2025 was £3.41m [E-2].",
          "Turnover for the year to 31 March 20250 was £3.41m [E-2]."]:
    r("INV-b", c, Q25, FIN)
# header/title qualifier around the (b) table
for t, h in [("# Five-year forecast", FIN_H), ("# Budget", FIN_H), ("# Restated figures", FIN_H),
             ("# Financial standing", ["Forecast year to 31 March", "Turnover", "Employees"]),
             ("# Financial standing", ["Half year to 31 March", "Turnover", "Employees"]),
             ("# Financial standing", ["Year to 31 March (forecast)", "Turnover", "Employees"]),
             ("# Financial standing", ["Financial year to 31 March", "Forecast turnover", "Employees"]),
             ("# Financial standing", ["Financial year to 31 March", "Turnover (excluding grants)", "Employees"]),
             ("# Financial standing", ["Financial year to 31 March", "Target turnover", "Employees"])]:
    r("INV-b-hdr", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", Q25, table(t, h, FIN_R, "- end"))
    r("BASE-b-hdr-in2025", "Turnover in 2025 was £3.41m [E-2].", Q25, table(t, h, FIN_R, "- end"))
# key in two tables of two passages / key elsewhere in prose
r("INV-b-dup", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", Q25, FIN + "\nIn 2025 we restated the figures.")
r("INV-b-2tbl", "Turnover for the year to 31 March 2025 was £4.00m [E-2].", "| 2025 | £4.00m | 95 |",
  FIN.replace("- Accounts were filed on time.", "") + "# Forecast\n" + table("", FIN_H, [["2025", "£4.00m", "95"], ["2027", "£5m", "110"]], "- end"))
# year-in-row-key collision: row keyed 2025 but under a column 'Year to 31 March' with month mismatch in title
r("INV-b-title", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", Q25,
  table("# Figures for the year to 30 June", FIN_H, FIN_R, "- end"))

# --- header companion
HQ = "Financial year to 31 March | Turnover | Employees"
r("HON-comp", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", HQ, FIN, extra=[Q25])
r("INV-comp", "Turnover for the year to 31 March 2025 was £3.82m [E-2].", HQ, FIN, extra=[Q25])
r("INV-comp", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", HQ, FIN, extra=["| 2026 | £3.82m | 100 |"])
r("INV-comp", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", HQ, FIN, extra=["| 2025 | £3.41m | 99 |"])   # fabricated sibling quote
r("INV-comp", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", HQ, FIN)
r("INV-comp", "Turnover was £3.41m [E-2].", "Turnover", FIN, extra=["2025 | £3.41m"])
r("INV-comp", HON_CLAIM, "Contract | Audit score", T, extra=["Eastvale offices | 93.1% | 16 | £412,000"])
r("INV-comp", "Marlowe Fen leisure centre scored 93.1% in 2025/26 [E-2].", "Contract | Audit score", T, extra=["Eastvale offices | 93.1% | 16 | £412,000"])
r("HON-comp", HON_CLAIM, "Contract | Audit score", T, extra=[QM])

for x in out:
    print(json.dumps(x, ensure_ascii=False))
