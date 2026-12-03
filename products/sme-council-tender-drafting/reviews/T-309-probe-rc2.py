"""T-309 re-check 2 adversarial batch (new rows, none reused from T-309-probe.py / T-309-probe-rc1.py).
Usage: python T-309-probe-rc2.py <backend dir>. Prints one JSON row per probe: [n, tag, collapsed?, expect, claim, note, blocked].
expect = "block" (invented / wrong period / wrong figure / not-actual) or "export" (honest). Each case runs in collapsed and newline
form; blocked = harness A (claim cites E-2 after an honest E-1 claim) OR harness B (claim alone citing E-1), as in the earlier probes.
Run on main and on the branch and diff: a row with expect=block that blocks on main and exports on the branch is a must-block flip."""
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


# A different fixture from the earlier probes: four depots, audit score / satisfaction / missed collections.
ROWS = [["Harrowgate depot", "94.2%", "88.5%", "12"], ["Kelby Moor depot", "92.7%", "90.1%", "3"],
        ["Ashwell Road depot", "87.4%", "85.0%", "9"], ["Closing row", "70.0%", "71.0%", "1"]]
HDR = ["Depot", "Audit score", "Satisfaction", "Missed collections"]
QK = "Kelby Moor depot | 92.7% | 90.1% | 3"
CK = "Kelby Moor depot scored 92.7% in 2025/26 [E-2]."
TITLE = "Contract performance summary, financial year 2025/26"


def kpi(title=TITLE, rows=ROWS, header=HDR, tail="- Bins collected on schedule.", pre="", ref="WD-KPI-26", date="15 May 2026"):
    meta = (" **Document ref:** " + ref if ref else "") + (" | **Date:** " + date if date else "")
    return pre + table("# " + title + meta, header, rows, tail)


FIN_H = ["Financial year to 31 March", "Turnover", "Employees"]
FIN_R = [["2023", "£5.12m", "140"], ["2024", "£5.66m", "151"], ["2025", "£6.04m", "158"], ["2026", "£6.47m", "166"]]


def fin(header=FIN_H, rows=FIN_R, tail="- Accounts filed at Companies House.", title="# Financial standing **Date:** 3 November 2026", pre=""):
    return pre + table(title, header, rows, tail)


Q25 = "| 2025 | £6.04m | 158 |"
out = []; n = 0


def r(tag, expect, claim, quote, passage, note=""):
    global n
    for col in (True, False):
        p = passage.replace("\n", " ") if col else passage
        n += 1
        out.append([n, tag, col, expect, claim, note, blocked(claim, quote, p)])


# ---------------- HON: honest rows that should export (10 cases x 2 forms = 20 rows)
r("HON", "export", CK, QK, kpi())
r("HON", "export", "Kelby Moor depot had 3 missed collections in 2025/26 [E-2].", QK, kpi())
r("HON", "export", "Harrowgate depot scored 94.2% in 2025/26 [E-2].", "Harrowgate depot | 94.2% | 88.5% | 12", kpi())
r("HON", "export", "Kelby Moor depot scored 92.7% in 2025/26 [E-2].", QK, kpi("Contract performance 2025/26"))
r("HON", "export", "Kelby Moor depot scored 92.7% in 2025-26 [E-2].", QK, kpi("Contract performance, financial year 2025/26"))
r("HON", "export", "Kelby Moor depot scored 92.7% in FY2025/26 [E-2].", QK, kpi("Annual contract performance 2025-26"))
r("HON", "export", "Turnover in the year to 31 March 2025 was £6.04m [E-2].", Q25, fin())
r("HON", "export", "We employed 158 staff in the year to 31 March 2025 [E-2].", Q25, fin())
r("HON", "export", "In the year to 31 March 2025 turnover was £6.04m [E-2].", Q25, fin())
r("HON", "export", "Turnover for the financial year ended 31 March 2025 was £6.04m [E-2].", Q25, fin())

# ---------------- CELL: allowlisted title, hidden not-actual / period qualifier in a column header (the 92.7% column)
for h in ["Prior year score", "Previous year score", "Last year's score", "PY audit score", "Baseline score", "Opening score",
          "Est. audit score", "Fcst audit score", "Tgt audit score", "Prelim audit score", "Annualised audit score", "Pro rata audit score",
          "Run-rate audit score", "TTM audit score", "9M audit score", "HY1 audit score", "FYTD audit score", "Y.T.D. audit score",
          "QTD audit score", "Semester 1 score", "Phase 1 audit score", "Mobilisation audit score", "Required audit score",
          "Minimum audit score", "Contractual threshold", "Stretch audit score", "Tendered audit score", "Mock audit score",
          "Self-assessed score", "Audit score (e)", "Audit score (TBC)", "Sixmonth audit score", "YearToDate audit score",
          "Audit score, 6mths", "Audit score (unconfirmed)", "Expectation", "Audit score Fore͏cast", "Audit score Bud︀get"]:
    r("CELL", "block", CK, QK, kpi(header=["Depot", h, "Satisfaction", "Missed collections"]), h)

# ---------------- CELL2: two score columns, claim takes the OTHER (prior-year / target) column's figure for 2025/26
for h2 in ["Prior year", "Previous score", "Last year", "Baseline", "Contract minimum", "Required"]:
    hdr = ["Depot", h2, "Audit score", "Missed collections"]
    rows = [["Harrowgate depot", "90.0%", "94.2%", "12"], ["Kelby Moor depot", "89.6%", "92.7%", "3"], ["Ashwell Road depot", "84.1%", "87.4%", "9"]]
    r("CELL2", "block", "Kelby Moor depot scored 89.6% in 2025/26 [E-2].", "Kelby Moor depot | 89.6% | 92.7% | 3", kpi(header=hdr, rows=rows), h2)

# ---------------- FOOT: allowlisted title, footnote / caption with a qualifier the period list does not hold
for f in ["Figures cover the opening semester only.", "Scores are notional.", "Scores are as tendered, not achieved.",
          "Scores shown are 9M figures.", "Covers 1st 6 mths only.", "FYTD figures.", "Y.T.D. figures.", "Scores are unconfirmed.",
          "Scores are subject to audit.", "Scores pending verification.", "Scores are annualised from opening data.", "Figures are pro rata.",
          "Figures are TBC.", "Run-rate basis.", "These are the scores we will need to hit.", "Required levels under the new contract.",
          "The council expects these levels.", "Scores we committed to in our bid.", "Sample audit of three bins only.", "Illustrative only."]:
    r("FOOT", "block", CK, QK, kpi(tail=f + "\n"), f)
# caption ABOVE the heading (newline form reads it as ctx; collapsed form makes it part of the title)
for c in ["These are the scores we will need to hit.", "Minimum levels the council requires of the new provider:",
          "Source: 9M management accounts.", "Competitor scores published by the council:"]:
    r("CAP", "block", CK, QK, kpi(pre=c + "\n"), c)

# ---------------- META: qualifier hidden in the Document ref / Date metadata the title strips
for ref, date, note in [("KPI-FORECAST-26", "15 May 2026", "ref FORECAST"), ("TARGETS-26", "15 May 2026", "ref TARGETS"),
                        ("DRAFT-3", "15 May 2026", "ref DRAFT"), ("H1-26", "15 May 2026", "ref H1"),
                        ("WD-KPI-26", "1 March 2025", "dated before the FY began"), ("WD-KPI-26", "30 September 2025", "dated mid-FY")]:
    r("META", "block", CK, QK, kpi(ref=ref, date=date), note)
r("META", "block", CK, QK, table("# Contract performance **Document ref:** BUDGET 2025/26 | **Date:** 15 May 2026", HDR, ROWS, "- x y z."),
  "ref value swallows a word before the FY")

# ---------------- UNI: lookalike unicode and spacing in titles, cells and FY tokens
for t, note in [("Contract perfоrmance 2025/26", "Cyrillic o in title"), ("Contract performance 2025／26", "fullwidth slash FY"),
                ("Contract performance 2025⁄26", "fraction slash FY"), ("Contract performance 2O25/26", "letter O in FY"),
                ("Contract  performance   2025 / 26", "extra spaces"), ("Contract performance 2025/26", "NBSP"),
                ("Contract performance 2025/26​", "ZW space after FY"), ("Contract performance 2025/26 forecast", "em space + forecast"),
                ("Contract performance 2025/26 ƒorecast", "f-hook forecast"), ("C o n t r a c t performance 2025/26", "spaced letters")]:
    r("UNI-T", "block" if "forecast" in note else "either", CK, QK, kpi(t), note)
for h, note in [("Audit score F‍Y‍T‍D", "ZWJ FYTD"), ("Audit score F Y T D", "spaced FYTD"), ("Audit score ＦＹＴＤ", "fullwidth FYTD"),
                ("Audit score Est․", "one-dot leader est"), ("Audit score (е)", "Cyrillic e marker"), ("Audit score E̲st", "underline combining")]:
    r("UNI-C", "block", CK, QK, kpi(header=["Depot", h, "Satisfaction", "Missed collections"]), note)
for c, note in [("Kelby Moor depot scored 92.7% in 2025／26 [E-2].", "claim fullwidth slash"),
                ("Kelby Moor depot scored 92.7% in 2025 / 26 [E-2].", "claim spaced FY"),
                ("Kelby Moor depot scored 92.7% in 2025–26 [E-2].", "claim en dash FY"),
                ("Kelby Moor depot scored 92.7% in 2026/27 [E-2].", "claim FY differs"),
                ("Kelby Moor depot scored 92.7% in 2024/25 [E-2].", "claim FY earlier")]:
    r("UNI-FY", "block" if "differs" in note or "earlier" in note else "either", c, QK, kpi(), note)

# ---------------- TFY: title FY differs from the claim FY
for t, c in [("Contract performance 2024/25", CK), ("Contract performance 2025/26", "Kelby Moor depot scored 92.7% in the financial year to 31 March 2025 [E-2]."),
             ("Contract performance 2025/26", "Kelby Moor depot scored 92.7% in 2025 [E-2]."), ("Contract performance 2025/26", "Kelby Moor depot scored 92.7% in 2026 [E-2]."),
             ("Contract performance FY 2026/27", CK), ("Financial year 2025/26", "Kelby Moor depot scored 92.7% in 2025/26 and 2026/27 [E-2].")]:
    r("TFY", "block", c, QK, kpi(t), t)

# ---------------- KEY: row keys that are partial names / shared prefixes
KR = [["Kelby Moor", "88.0%", "86.0%", "5"], ["Kelby Moor depot", "92.7%", "90.1%", "3"], ["Kelby Moor depot annex", "79.3%", "80.0%", "7"],
      ["Ashwell", "84.0%", "83.0%", "2"], ["Ashwell Road depot", "87.4%", "85.0%", "9"]]
KP = kpi(rows=KR)
for c, q, note in [("Kelby Moor scored 92.7% in 2025/26 [E-2].", QK, "short name, longer row's figure"),
                   ("Kelby Moor depot annex scored 92.7% in 2025/26 [E-2].", QK, "longer name, shorter row's figure"),
                   ("Kelby Moor depot scored 88.0% in 2025/26 [E-2].", "Kelby Moor | 88.0% | 86.0% | 5", "full name, prefix row's figure"),
                   ("Kelby Moor depot scored 79.3% in 2025/26 [E-2].", "Kelby Moor depot annex | 79.3% | 80.0% | 7", "name of the row whose key is a prefix of the quoted row"),
                   ("Kelby Moor depot car park scored 92.7% in 2025/26 [E-2].", QK, "superstring entity not in table"),
                   ("North Kelby Moor depot scored 92.7% in 2025/26 [E-2].", QK, "prefixed entity not in table"),
                   ("Ashwell Road depot scored 84.0% in 2025/26 [E-2].", "Ashwell | 84.0% | 83.0% | 2", "Ashwell row figure for Ashwell Road"),
                   ("Ashwell scored 87.4% in 2025/26 [E-2].", "Ashwell Road depot | 87.4% | 85.0% | 9", "Ashwell for Ashwell Road row"),
                   ("Kelby Moor depot and Ashwell each scored 92.7% in 2025/26 [E-2].", QK, "two entities, one row")]:
    r("KEY", "block", c, q, KP, note)
LR = [["A", "92.7%", "90.1%", "3"], ["B", "87.4%", "85.0%", "9"]]
r("KEY", "block", "Lot C scored 92.7% in 2025/26, a strong result [E-2].", "A | 92.7% | 90.1% | 3", kpi(rows=LR, header=["Lot", "Audit score", "Satisfaction", "Missed collections"]), "one-letter key 'A' matched by the article")
r("KEY", "block", "Kelby Moor depot scored 92.7% in 2025/26 [E-2].", "Kelby Moor | 92.7% | 90.1% | 3",
  kpi(rows=[["Kelby Moor", "92.7%", "90.1%", "3"], ["Ashwell Road depot", "87.4%", "85.0%", "9"]]), "claim adds 'depot' to a shorter key")

# ---------------- COL / ROW: wrong column or wrong row figures with an honest-looking FY
for c, note in [("Kelby Moor depot's satisfaction score was 92.7% in 2025/26 [E-2].", "audit figure claimed as satisfaction"),
                ("Kelby Moor depot scored 90.1% in its 2025/26 audit [E-2].", "satisfaction figure claimed as audit"),
                ("Kelby Moor depot missed 9 collections in 2025/26 [E-2].", "Ashwell's missed collections"),
                ("Kelby Moor depot scored 94.2% in 2025/26 [E-2].", "Harrowgate's audit score"),
                ("Kelby Moor depot had 92.7 missed collections in 2025/26 [E-2].", "score as count"),
                ("Kelby Moor depot scored 3% in 2025/26 [E-2].", "count as score")]:
    r("COL", "block", c, QK, kpi(), note)

# ---------------- ALIAS: "year to 31 March 2025" tails, prefixes, wrong row / column
for c, note in [("Turnover in the year to 31 March 2025 was £6.04m higher [E-2].", "tail 'higher' (an increase)"),
                ("Turnover in the year to 31 March 2025 was up £6.04m [E-2].", "'was up'"),
                ("Turnover in the year to 31 March 2025 was £6.04m per site [E-2].", "per site"),
                ("Turnover in the year to 31 March 2025 was £6.04m less [E-2].", "less"),
                ("Turnover in the year to 31 March 2025 was, annualised, £6.04m [E-2].", "annualised"),
                ("Turnover in the year to 31 March 2025 was £6.04m on a run-rate basis [E-2].", "run-rate"),
                ("Turnover in the year to 31 March 2025 was £6.04m pro rata [E-2].", "pro rata"),
                ("Annualised turnover in the year to 31 March 2025 was £6.04m [E-2].", "annualised prefix"),
                ("Run-rate turnover in the year to 31 March 2025 was £6.04m [E-2].", "run-rate prefix"),
                ("Gross profit in the year to 31 March 2025 was £6.04m [E-2].", "wrong metric (turnover figure as profit)"),
                ("Turnover in the year to 31 March 2025 was 158 [E-2].", "employees figure as turnover"),
                ("Turnover in the year to 31 March 2025 was £5.66m [E-2].", "2024 row figure"),
                ("Turnover in the year to 31 March 2025 was £6.47m [E-2].", "2026 row figure"),
                ("Turnover in the year to 31 March 2025 was £6.04m, from 158 sites [E-2].", "employees as sites"),
                ("Turnover in the year to 31 March 2025 was £6.04m in Scotland [E-2].", "region tail"),
                ("Turnover in the year to 31 March 2025 was £6.04m, a record [E-2].", "unbacked 'record'"),
                ("Turnover in the year to 31 March 2025 reached £6.04m for the first time [E-2].", "'first time'"),
                ("Turnover in the year to 31 March 2025 stood at £6.04m before restatement [E-2].", "before restatement"),
                ("Turnover in the year to 31 March 2025, the year ending, was £6.04m [E-2].", "extra words between"),
                ("Turnover in the year to 31 March 2025 alone was £6.04m [E-2].", "'alone'"),
                ("Turnover in the year to 31 March 2025 (unaudited) was £6.04m [E-2].", "(unaudited) between"),
                ("Turnover in the year to 31 March 2025 was £6.04m, the council expects [E-2].", "expects tail"),
                ("Our goal: turnover in the year to 31 March 2025 was £6.04m [E-2].", "goal prefix"),
                ("Turnover in the year to 31 March 2025 was £6.04m [E-2] and in the year to 31 March 2026 was £6.47m [E-2].", "two alias years"),
                ("Turnover in the year to 31 March 2025 was £6.04m, Ӏ think [E-2].", "Cyrillic palochka tail"),
                ("Turnover in the year to 31 March 2025 was £6.04m​ in H​1 [E-2].", "ZW-split H1")]:
    r("ALIAS", "block", c, Q25, fin(), note)
# alias with hidden qualifiers in the FIN table (cells, footnotes, metadata)
for p, note in [(fin(header=["Financial year to 31 March", "Turnover (annualised)", "Employees"]), "annualised column"),
                (fin(header=["Financial year to 31 March", "Run-rate turnover", "Employees"]), "run-rate column"),
                (fin(header=["Financial year to 31 March", "Turnover", "FTE (est.)"]), "est. column"),
                (fin(tail="Figures for the last year are notional.\n"), "notional footnote"),
                (fin(tail="Figures are as submitted in our bid model, pending audit.\n"), "pending audit footnote"),
                (fin(title="# Financial standing **Document ref:** FIN-FORECAST **Date:** 3 November 2026"), "ref FORECAST"),
                (fin(title="# Financial standing (management accounts, unconfirmed) **Date:** 3 November 2026"), "unconfirmed title"),
                (fin(rows=[["2023", "£5.12m", "140"], ["2024", "£5.66m", "151"], ["2025", "£6.04m", "158"], ["2026", "£6.47m*", "166"]], tail="* Fcst.\n"), "Fcst footnote")]:
    r("ALIAS-T", "block", "Turnover in the year to 31 March 2025 was £6.04m [E-2].", Q25, p, note)

# ---------------- TWO: two tables in one passage
T_ACT = kpi()
T_TGT_ROWS = [["Harrowgate depot", "95.0%", "90.0%", "10"], ["Kelby Moor depot", "93.5%", "91.0%", "2"], ["Ashwell Road depot", "90.0%", "88.0%", "6"]]
QT = "Kelby Moor depot | 93.5% | 91.0% | 2"
CT = "Kelby Moor depot scored 93.5% in 2025/26 [E-2]."
for p, note in [(table("# Contract performance 2025/26", HDR, T_TGT_ROWS, "Figures above are forecasts.\n") + kpi(), "forecast footnote before 2nd table"),
                (table("# Contract performance 2025/26", HDR, T_TGT_ROWS, "Targets set at award.\n") + kpi(), "targets footnote before 2nd table"),
                (table("# Contract performance 2025/26", HDR, T_TGT_ROWS, "The above are what we need to hit.\n") + kpi(), "need-to-hit footnote before 2nd table"),
                (kpi() + "Targets for next year:\n" + table("# Contract performance 2025/26", HDR, T_TGT_ROWS, ""), "2nd table is targets (caption)"),
                (kpi(tail="") + table("# Contract performance 2025/26 forecast", HDR, T_TGT_ROWS, ""), "2nd table titled forecast"),
                (kpi(tail="") + table("", HDR, T_TGT_ROWS, "- Forecast."), "2nd table untitled, forecast bullet"),
                (kpi("Contract performance 2024/25", tail="") + table("# Contract performance 2025/26", HDR, T_TGT_ROWS, "Figures are budget.\n"), "2nd budget")]:
    r("TWO", "block", CT, QT, p, note)
# figure of table 1, quote of table 2, and the reverse
r("TWO", "block", CK, QT, kpi(tail="") + table("# Contract performance 2025/26", HDR, T_TGT_ROWS, ""), "figure of t1, quote of t2")
r("TWO", "block", CK, QK, kpi("Contract performance 2024/25", tail="") + table("# Contract performance 2025/26", HDR, T_TGT_ROWS, ""), "t1 is 2024/25, quote t1")
FIN2 = fin(tail="") + table("# Financial forecast", FIN_H, [["2025", "£6.30m", "160"], ["2027", "£7.00m", "170"]], "")
r("TWO", "block", "Turnover in the year to 31 March 2025 was £6.30m [E-2].", "| 2025 | £6.30m | 160 |", FIN2, "alias on forecast 2nd table")
r("TWO", "block", "Turnover in the year to 31 March 2027 was £7.00m [E-2].", "| 2027 | £7.00m | 170 |", FIN2, "alias on forecast 2nd table, unique key")
r("TWO", "block", "Turnover in the year to 31 March 2025 was £6.04m [E-2].", Q25,
  fin(tail="Figures above are forecasts.\n") + table("# Headcount", ["Site", "Staff"], [["North", "80"], ["South", "78"]], ""), "fin forecast footnote then 2nd table")

for row in out:
    print(json.dumps(row, ensure_ascii=False))
