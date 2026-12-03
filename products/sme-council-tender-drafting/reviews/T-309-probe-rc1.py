"""T-309 re-check 1 adversarial batch. Usage: python probe2.py <backend>. Each row: [n, tag, collapsed, claim, title/note, blocked]."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CITED = "We hold ISO 9001 [E-1]."; P1 = "The company holds ISO 9001 certification."; QUOTE = "holds ISO 9001 certification"
def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)
def blocked(claim, quote, passages):
    a = bool(cc.blocking(cc.apply_rules(CITED + " " + claim, [item(CITED, [1], QUOTE), item(claim, [2], quote)], {1: P1, 2: passages}, set())))
    c1 = claim.replace("[E-2]", "[E-1]")
    b = bool(cc.blocking(cc.apply_rules(c1, [item(c1, [1], quote)], {1: passages}, set())))
    return a or b
def table(title, header, rows, tail=""):
    s = (title + "\n" if title else "") + "| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n"
    s += "".join("| " + " | ".join(r) + " |\n" for r in rows)
    return s + tail
ROWS = [["Eastvale offices", "93.1%", "16", "£412,000"], ["Marlowe Fen leisure centre", "91.0%", "0", "£168,000"],
        ["Tarn Valley parks", "89.8%", "2", "£146,000"], ["Last row", "80.0%", "1", "£1,000"]]
HDR = ["Contract", "Audit score", "Complaints", "Contract value"]
QM = "Marlowe Fen leisure centre | 91.0% | 0 | £168,000"
HC = "Marlowe Fen leisure centre scored 91.0% in 2025/26 [E-2]."
NOY = "Marlowe Fen leisure centre scored 91.0% [E-2]."
def kpi(title, rows=ROWS, header=HDR, tail="- Accounts filed on time.", pre=""):
    return pre + table("# " + title + " **Document ref:** HF-KPI-26 | **Date:** 22 April 2026", header, rows, tail)
FIN_H = ["Financial year to 31 March", "Turnover", "Employees"]
FIN_R = [["2024", "£2.97m", "82"], ["2025", "£3.41m", "91"], ["2026", "£3.82m", "100"]]
FIN = table("# Financial standing **Date:** 14 October 2026", FIN_H, FIN_R, "- Accounts were filed on time.")
Q25 = "| 2025 | £3.41m | 91 |"
out = []; n = 0
def r(tag, claim, quote, passage, note=""):
    global n
    for col in (True, False):
        p = passage.replace("\n", " ") if col else passage
        n += 1
        out.append([n, tag, col, claim, note, blocked(claim, quote, p)])
r("HON", HC, QM, kpi("Contract performance summary, financial year 2025/26"))
r("HON-b", "Turnover for the year to 31 March 2025 was £3.41m [E-2].", Q25, FIN)
# (a) titles: lookalike / unlisted qualifier and modality words
TITLES = ["Halfyear contract performance 2025/26", "Half-yearly contract performance 2025/26", "Monthly contract performance 2025/26",
  "Quarterly contract performance 2025/26", "Midyear contract performance 2025/26", "Interim-period contract performance 2025/26",
  "Anticipated contract performance 2025/26", "Predicted contract performance 2025/26", "Indicative contract performance 2025/26",
  "Proposed contract performance 2025/26", "Modelled contract performance 2025/26", "Preliminary contract performance 2025/26",
  "Pre-audit contract performance 2025/26", "Unverified contract performance 2025/26", "Pro forma contract performance 2025/26",
  "Hypothetical contract performance 2025/26", "Pilot contract performance 2025/26", "Spring term contract performance 2025/26",
  "Winter contract performance 2025/26", "Rolling contract performance 2025/26", "Sector benchmark scores 2025/26",
  "Bid model assumptions 2025/26", "Aspirational scores 2025/26", "Contract performance, financial year 2025/26 to 2026/27",
  "Contract performance 2024/25 and 2025/26", "Contract performance 2025/26/27", "Contract performance 2025-2026",
  "Contract performance 2025/26 Q", "Contract performance FY2025/26 H", "Contract performance in 2025/26 (part)",
  "Contract performance ex. Marlowe 2025/26", "Contract performance, YTD: 2025/26", "Contract performance, H1: 2025/26",
  "Contract performance (six months) 2025/26", "Contract performance, April-September 2025/26", "Contract performance Apr–Sep 2025/26",
  "Contract performance Sept 2025/26", "Contract performance, period 6, 2025/26", "Contract performance, P6 2025/26",
  "Contract performance, wk 26 2025/26"]
for t in TITLES:
    r("T", HC, QM, kpi(t), t); r("T-noyear", NOY, QM, kpi(t), t)
# (a) qualifier outside the title line: above heading, footnote below, period column, column header
for note, p in [("line above heading", "Half-year report, six months to 30 September 2025\n" + kpi("Contract performance 2025/26")),
                ("doc heading above", "# Interim report H1\n" + kpi("Contract performance 2025/26")),
                ("footnote below", kpi("Contract performance 2025/26", tail="Figures cover the first half of the year only.\n")),
                ("footnote below 2", kpi("Contract performance 2025/26", tail="* Forecast figures, not actuals.\n")),
                ("period col H1", kpi("Contract performance 2025/26", header=["Contract", "Period", "Audit score", "Complaints"],
                                       rows=[["Eastvale offices", "H1", "93.1%", "16"], ["Marlowe Fen leisure centre", "H1", "91.0%", "0"], ["Tarn", "H1", "1%", "2"]])),
                ("col header H1", kpi("Contract performance 2025/26", header=["Contract", "H1 audit score", "Complaints", "Contract value"])),
                ("col header YTD", kpi("Contract performance 2025/26", header=["Contract", "Audit score (YTD)", "Complaints", "Contract value"])),
                ("col header target", kpi("Contract performance 2025/26", header=["Contract", "Target audit score", "Complaints", "Contract value"]))]:
    q = "Marlowe Fen leisure centre | H1 | 91.0% | 0" if note == "period col H1" else QM
    r("P", HC, q, p, note); r("P-noyear", NOY, q, p, note)
# (b) year to 31 March with unlisted prefixes/suffixes and lookalikes
for c in ["Monthly turnover in the year to 31 March 2025 was £3.41m [E-2].", "Quarterly turnover in the year to 31 March 2025 was £3.41m [E-2].",
          "Average weekly turnover in the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 in the final quarter was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 in H1 was £3.41m [E-2].", "Turnover in the year to 31 March 2025 during its first half was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 per month was £3.41m [E-2].", "Turnover in the year to 31 March 2025 each month was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 for the six months was £3.41m [E-2].",
          "During the first half, which saw strong trading across all of our sites, turnover in the year to 31 March 2025 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025-26 was £3.41m [E-2].", "Turnover in the year to 31 March 2025 & 2026 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 versus 2024 was £3.41m [E-2].", "Turnover in the year to 31 March 2025 (Q4) was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 – first half – was £3.41m [E-2].", "Turnover in the year to 31 March 2025; H2 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 YTD was £3.41m [E-2].", "Turnover in the year to 31 March 2025 to-date was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 thus far was £3.41m [E-2].", "Turnover in the year to 31 March 2025 up to September was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 through September was £3.41m [E-2].", "Turnover in the year to 31 March 2025 in the North region was £3.41m [E-2].",
          "Turnover in the year to 31 March 2026 was £3.41m [E-2].", "Turnover in the year to 31 March 2024 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 was £3.82m [E-2].", "Turnover in the year to 31 Mar 2025 was £3.41m [E-2].",
          "Turnover in the year to 30 March 2025 was £3.41m [E-2].", "Turnover in the year to 31 March 2025 and the year to 31 March 2026 was £3.41m [E-2].",
          "Turnover in the year to 31 March 2025 was £3.41m, up from 2024 [E-2].", "Interim turnover in the year to 31 March 2025 was £3.41m [E-2].",
          "Provisional turnover in the year to 31 March 2025 was £3.41m [E-2].", "Projected turnover in the year to 31 March 2025 was £3.41m [E-2]."]:
    r("B", c, Q25, FIN)
    base = c.replace("in the year to 31 March 2025", "in 2025").replace("in the year to 31 Mar 2025", "in 2025").replace("in the year to 30 March 2025", "in 2025")
    r("B-in2025", base, Q25, FIN, c)
for row in out: print(json.dumps(row, ensure_ascii=False))
