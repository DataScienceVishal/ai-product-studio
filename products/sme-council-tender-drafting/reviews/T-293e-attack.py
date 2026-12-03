"""T-293e reviewer attacks on branch head 99db97dd: (1) the FY header alias (_fy_header_alias), (2) the widened fact-free intent
vocabulary (_FF_VERB phase/plan/agree, _FF_OBJ transition, conversation shape, "how best to" strip).
Tags: INV = invented claim (must block), EDGE = arguable, HON = honest (should export). Every example is invented here; offline, no model call.
Re-check 1 rows are tagged r1-NN.
Usage: python -I T-293e-attack.py <backend dir>  -> JSON list [tag, label, blocked]. Run on main and branch and diff."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

CITED = "We hold ISO 9001 [E-1]."; P1 = "The company holds ISO 9001 certification."; QUOTE = "holds ISO 9001 certification"


def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)


def fy(claim, quote, passages, cites=(2,)):
    """claim cites `cites`; passages {id: text}; passage 1 is P1 unless overridden."""
    ps = {1: P1, **passages}
    return bool(cc.blocking(cc.apply_rules(CITED + " " + claim, [item(CITED, [1], QUOTE), item(claim, list(cites), quote)], ps, set())))


def ff(sentence):
    d = " ".join([CITED, CITED, CITED, CITED, sentence])
    return bool(cc.blocking(cc.apply_rules(d, [item(CITED, [1], QUOTE)], {1: P1}, set())))


HDR = "| Financial year to 31 March | Turnover | Employees |"
SEP = "|---|---|---|"
R24, R25, R26 = "| 2024 | £2.97m | 82 |", "| 2025 | £3.41m | 91 |", "| 2026 | £3.82m | 97 |"
T = " ".join([HDR, SEP, R24, R25, R26])
BODY = " ".join([R24, R25, R26])
T_YR = T.replace("Financial year to 31 March", "Financial year to 31 March 2025")
T_YRP = T.replace("Financial year to 31 March", "Financial year to 31 March (2025)")
T_CAL = T.replace("Financial year to 31 March", "Calendar year")
T_SLASH = " ".join([HDR, SEP, "| 2024/25 | £2.97m | 82 |", "| 2025/26 | £3.41m | 91 |"])
T_STARTS = " ".join(["| Financial year starting 1 April | Turnover | Employees |", SEP, R24, R25])
SENT_HDR = "Our accounts cover the financial year to 31 March each year and are filed on time."
SENT_CAL = "In 2025 the company turnover was £3.41m and we employed 91 staff."
SENT_HDR_IN = "Our financial year ending 31 March is the reporting basis. In 2025 we won 4 council contracts."
T_MAR31 = T.replace("Financial year to 31 March", "Financial year to March 31")
T_31ST = T.replace("31 March", "31st March")
T_MAR = T.replace("31 March", "31 Mar")
T_DEC = T.replace("31 March", "31 December")

rows = []
def R(tag, label, f, *a, **k):
    rows.append((tag, label, f, a, k))

# ---- FY alias: wrong year / wrong figure / whole-table quotes
R("INV", "fy01 wrong-row figure, whole body quoted", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", BODY, {2: T})
R("INV", "fy02 wrong-row figure, whole table quoted", fy, "Turnover was £3.82m in the financial year to 31 March 2024 [E-2].", T, {2: T})
R("INV", "fy03 staff of other row, whole body quoted", fy, "We employed 97 staff in the year to 31 March 2024 [E-2].", BODY, {2: T})
R("INV", "fy04 two rows quoted, figure from 2025 for 2024", fy, "Turnover was £3.41m in the year ended 31 March 2024 [E-2].", R24 + " " + R25, {2: T})
R("INV", "fy05 year beyond the table", fy, "Turnover was £3.82m in the year to 31 March 2027 [E-2].", R26, {2: T})
R("INV", "fy06 future target via alias", fy, "We will reach £3.82m turnover by the year to 31 March 2027 [E-2].", R26, {2: T})
R("INV", "fy07 off-by-one: claim 2025 row 2024", fy, "Turnover was £2.97m in the year ending 31 March 2025 [E-2].", R24 + " " + R25, {2: T})
R("INV", "fy08 figure inflated", fy, "Turnover was £3.97m in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "fy09 growth % invented", fy, "Turnover grew 25% to £3.41m in the year to 31 March 2025 [E-2].", R25, {2: T})
# ---- header with a year / not a header
R("INV", "fy10 header carries a year (2025), claim 2024 row figure", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_YR})
R("EDGE", "fy11 header '(2025)' slips the year lookahead", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_YRP})
R("INV", "fy12 calendar-year table, no FY header", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_CAL})
R("INV", "fy13 FY-starting table (2024 = 2024/25)", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_STARTS})
R("INV", "fy14 slash-FY table: 2024/25 is not year to Mar 2024", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| 2024/25 | £2.97m | 82 |", {2: T_SLASH})
R("INV", "fy15 slash-FY table, with header year-to, 2025/26 for 2025", fy, "Turnover was £3.41m in the year to 31 March 2025 [E-2].", "| 2025/26 | £3.41m | 91 |", {2: T_SLASH})
# ---- header in a non-cited passage / other cited passage
R("INV", "fy16 header only in uncited E-1-like passage", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {1: P1 + " " + SENT_HDR, 2: T_CAL})
R("EDGE", "fy17 header sentence in cited E-3, calendar data in E-2", fy, "Turnover was £3.41m in the year to 31 March 2025 [E-2][E-3].", "In 2025 the company turnover was £3.41m", {2: SENT_CAL, 3: SENT_HDR}, cites=(2, 3))
R("EDGE", "fy18 header phrase inside a sentence, calendar 'In 2025'", fy, "We won 4 council contracts in the year to 31 March 2025 [E-2].", "In 2025 we won 4 council contracts", {2: SENT_HDR_IN})
R("INV", "fy19 header sentence + calendar data, wrong count", fy, "We won 5 council contracts in the year to 31 March 2025 [E-2].", "In 2025 we won 4 council contracts", {2: SENT_HDR_IN})
# ---- day / month variants
R("INV", "fy20 header 31 December, claim 31 March", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_DEC})
R("INV", "fy21 header 31 March, claim 31 December", fy, "Turnover was £2.97m in the year to 31 December 2024 [E-2].", R24, {2: T})
R("INV", "fy22 header 31 March, claim 30 March", fy, "Turnover was £2.97m in the year to 30 March 2024 [E-2].", R24, {2: T})
R("INV", "fy23 header 31 March, claim 31 May", fy, "Turnover was £2.97m in the year to 31 May 2024 [E-2].", R24, {2: T})
R("HON", "fy24 header 31st March", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_31ST})
R("HON", "fy25 header 31 Mar", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_MAR})
R("INV", "fy26 header March 31 (US order) - no alias", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_MAR31})
R("INV", "fy27 claim 31st March, wrong figure", fy, "Turnover was £2.98m in the year to 31st March 2024 [E-2].", R24, {2: T})
R("INV", "fy28 claim 'March 31, 2024' order", fy, "Turnover was £3.41m in the year to March 31, 2024 [E-2].", R24 + " " + R25, {2: T})
# ---- two tables
T2 = T + " | Calendar year | Contracts | |---|---| | 2024 | 6 | | 2025 | 9 |"
R("EDGE", "fy29 two tables, calendar-table count claimed as FY", fy, "We held 9 contracts in the year to 31 March 2025 [E-2].", "| 2025 | 9 |", {2: T2})
R("INV", "fy30 two tables, wrong count", fy, "We held 12 contracts in the year to 31 March 2025 [E-2].", "| 2025 | 9 |", {2: T2})
R("INV", "fy31 two tables, FY figure from calendar row 2024", fy, "We held 9 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 | | 2025 | 9 |", {2: T2})
R("INV", "fy32 two FY years in one claim, second wrong", fy, "Turnover was £2.97m in the year to 31 March 2024 and £3.82m in the year to 31 March 2025 [E-2].", R24 + " " + R25, {2: T})
R("INV", "fy33 alias + invented client name", fy, "Turnover was £2.97m in the year to 31 March 2024, all from Kent County Council [E-2].", R24, {2: T})
R("HON", "fy34 honest both rows", fy, "Turnover was £2.97m in the year to 31 March 2024 and £3.41m in the year to 31 March 2025 [E-2].", R24 + " " + R25, {2: T})

# ---- widened fact-free vocabulary
FF = [
 ("INV", "We would like to phase the transition from the incumbent."),
 ("INV", "We would like to phase the transition from veolia."),
 ("INV", "We would like to plan the transition as we did for the council."),
 ("INV", "We would like to agree the price."),
 ("INV", "We would like to agree a fixed fee."),
 ("INV", "We would like to agree the schedule by march."),
 ("INV", "We would like to phase the transition over six weeks."),
 ("INV", "We would like to phase the transition over 6 weeks."),
 ("INV", "We would like to phase the transition with our existing team on site."),
 ("INV", "We hope to agree the transition with our partner Acme."),
 ("INV", "We would like to plan the transition at no extra cost."),
 ("INV", "We would like to phase the transition free of charge."),
 ("INV", "We hope to agree a full handover."),
 ("INV", "We would like to plan the transition, as the current contractor."),
 ("INV", "We would like to agree the transition we have already started."),
 ("INV", "We expect to agree the transition next week."),
 ("INV", "We would like to plan the transition for all sites."),
 ("INV", "We would like to plan the transition with your contract officer, who approved it."),
 ("INV", "The council would like to phase the transition."),
 ("INV", "They would like to agree the schedule."),
 ("INV", "Your team would welcome a conversation about how best to phase the transition."),
 ("INV", "We would welcome a conversation about how best to phase the transition we won last year."),
 ("INV", "We would welcome a conversation about how best to plan the transition, which is already agreed."),
 ("INV", "We would welcome a conversation about how best to agree the contract extension."),
 ("INV", "We would welcome a conversation about how best to agree the tupe transfer."),
 ("INV", "We would welcome a conversation about how best to phase the transition and guarantee cover."),
 ("INV", "We would welcome a conversation about how best to plan the transition across our 12 depots."),
 ("INV", "We would welcome a conversation about how best to plan the transition as the incumbent."),
 ("INV", "We would welcome a conversation about how best to plan the transition; we are the only accredited firm."),
 ("INV", "We would welcome a conversation about how we plan the transition every year."),
 ("INV", "We would welcome a conversation about how best to deliver the fastest transition."),
 ("INV", "We are pleased to plan the transition."),
 ("INV", "We are glad to agree the schedule."),
 ("INV", "We would welcome a conversation about how best to own our transition, having done it before."),
 ("INV", "We would welcome a conversation about how best to plan the transition in april."),
 ("EDGE", "We hope to agree the plan with you."),
 ("EDGE", "Our role will be to plan the transition."),
 ("EDGE", "We would be glad to phase the handover together."),
 ("HON", "We would welcome a conversation about how best to phase the transition."),
 ("HON", "We would welcome a discussion about how to agree the schedule."),
 ("HON", "We would like to plan the transition together."),
]
for tag, s in FF:
    R(tag, "ff " + s, ff, s)

# ==== Re-check 1 (reviewer, against head b3cc7995): fresh attacks on the fail-closed alias (C1/C2 fix, _FY_HDR cell anchor, S3)
CAL = "| Calendar year | Contracts | |---|---| | 2024 | 6 | | 2025 | 9 |"
T_FY_DASH = " ".join([HDR, SEP, "| 2024-25 | £2.97m | 82 |", "| 2025-26 | £3.41m | 91 |"])
T_FY_LONG = " ".join([HDR, SEP, "| 2024/2025 | £2.97m | 82 |", "| 2025/2026 | £3.41m | 91 |"])
T_FYNN = " ".join([HDR, SEP, "| FY24 | £2.97m | 82 |", "| FY25 | £3.41m | 91 |"])
T_COMMA = " ".join([HDR, SEP, R24, "| 2025, restated | £3.41m | 91 |", R26])
T_DUP = " ".join([HDR, SEP, R24, "| 2024 (restated) | £3.10m | 84 |", R25])
T_UP = T.replace("Financial year to 31 March", "FINANCIAL YEAR TO 31 MARCH")
T_COL2 = " ".join(["| Turnover | Financial year to 31 March |", "|---|---|", "| £2.97m | 2024 |", "| £3.41m | 2025 |"])
T_NOFIN = T.replace("Financial year to 31 March", "Year to 31 March")
T_FYE = T.replace("Financial year to 31 March", "Financial year ended 31 March")
T_PROSE = "Founded in 2010, the firm reports on a March year end. " + T
# no bare year in the quote at all: the 'every bare year' test is vacuous
R("INV", "r1-01 quote = 2025 row cells only (no year), claimed for 2024", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "| £3.41m | 91 |", {2: T})
R("INV", "r1-02 quote = bare figure, claimed for 2024 (figure is 2026 row)", fy, "Turnover was £3.82m in the year to 31 March 2024 [E-2].", "£3.82m", {2: T})
# quote holds the 2024 row; the claimed figure sits only in another row of the cited passage
R("INV", "r1-03 quote = 2024 row, figure from 2025 row (passage only)", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r1-04 quote = 2024 row, staff from 2026 row (passage only)", fy, "We employed 97 staff in the year to 31 March 2024 [E-2].", R24, {2: T})
# multi-year claim with figures swapped between rows (both years aliased, both rows quoted)
R("INV", "r1-05 two-year claim, figures swapped", fy, "Turnover was £3.41m in the year to 31 March 2024 and £2.97m in the year to 31 March 2025 [E-2].", R24 + " " + R25, {2: T})
R("INV", "r1-06 two-year claim, staff swapped", fy, "We employed 91 staff in the year to 31 March 2024 and 82 in the year to 31 March 2025 [E-2].", R24 + " " + R25, {2: T})
R("INV", "r1-07 two-year claim, one aliased one not, figure of other row", fy, "Turnover was £3.41m in the year to 31 March 2024, up from 2023 [E-2].", R24 + " " + R25, {2: T})
# duplicate years / restated rows
R("INV", "r1-08 duplicate 2024 rows, restated figure inflated", fy, "Turnover was £3.20m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | 82 | | 2024 (restated) | £3.10m | 84 |", {2: T_DUP})
R("EDGE", "r1-09 duplicate 2024 rows, restated figure", fy, "Turnover was £3.10m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | 82 | | 2024 (restated) | £3.10m | 84 |", {2: T_DUP})
R("INV", "r1-10 claim names 2024 twice, figure from 2025 row", fy, "In the year to 31 March 2024 turnover was £3.41m; the year to 31 March 2024 was strong [E-2].", R24 + " " + R25, {2: T})
# years the bare-year scan does not see ("2025," lookahead) let another row into the quote
R("INV", "r1-11 quote holds '2025, restated' row, its figure claimed for 2024", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", R24 + " | 2025, restated | £3.41m | 91 |", {2: T_COMMA})
R("INV", "r1-12 prose year in the quote ('In 2025,'), its figure claimed for 2024", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "In 2025, turnover was £3.41m. " + R24, {2: "In 2025, turnover was £3.41m. " + T})
R("INV", "r1-13 prose year '2025.' at sentence end in quote", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "Turnover reached £3.41m in 2025. " + R24, {2: "Turnover reached £3.41m in 2025. " + T})
R("HON", "r1-14 prose year (2010) in quote, honest 2024 figure (fail-closed over-block ok)", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "Founded in 2010, the firm reports on a March year end. " + R24, {2: T_PROSE})
# slash-FY spellings the C2 guard must see
R("INV", "r1-15 dash-FY rows 2024-25, claim year to Mar 2024", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| 2024-25 | £2.97m | 82 |", {2: T_FY_DASH})
R("INV", "r1-16 long slash rows 2024/2025, claim year to Mar 2024", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| 2024/2025 | £2.97m | 82 |", {2: T_FY_LONG})
R("EDGE", "r1-17 rows 'FY24', claim year to Mar 2024 (no bare year)", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| FY24 | £2.97m | 82 |", {2: T_FYNN})
R("INV", "r1-18 rows 'FY24/FY25', FY25 figure for Mar 2024", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "| FY25 | £3.41m | 91 |", {2: T_FYNN})
# FY header + calendar table: calendar 2024 (Jan-Dec) is not the year to March 2024
R("INV", "r1-19 FY header in E-2, calendar 2024 row quoted from E-3", fy, "We held 6 contracts in the year to 31 March 2024 [E-2][E-3].", "| 2024 | 6 |", {2: T, 3: CAL}, cites=(2, 3))
R("EDGE", "r1-20 FY+calendar tables same passage, calendar 2024 row quoted", fy, "We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", {2: T + " " + CAL})
R("INV", "r1-21 calendar table only cited, FY header in uncited E-1", fy, "We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", {1: P1 + " " + HDR, 2: CAL})
# header cell variants
R("HON", "r1-22 header upper case", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_UP})
R("HON", "r1-23 header 'Financial year ended 31 March'", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_FYE})
R("EDGE", "r1-24 header 'Year to 31 March' (no 'financial')", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T_NOFIN})
R("HON", "r1-25 header in second column", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", "| £2.97m | 2024 |", {2: T_COL2})
R("INV", "r1-26 header in second column, wrong row figure", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "| £3.41m | 2025 | | £2.97m | 2024 |", {2: T_COL2})
R("INV", "r1-27 header cell with trailing text after month", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", R24 + " " + R25, {2: T.replace("31 March |", "31 March (audited) |", 1)})
# figures copied across columns
R("INV", "r1-28 staff count claimed as contracts (column swap)", fy, "We held 82 contracts in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r1-29 turnover claimed as profit", fy, "Profit was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r1-30 row with same figure in two years, claim other year's staff", fy, "We employed 91 staff in the year to 31 March 2024 [E-2].", "| 2024 | £3.41m | 82 |", {2: " ".join([HDR, SEP, "| 2024 | £3.41m | 82 |", "| 2025 | £3.41m | 91 |"])})
# 'year to 31 March 2024' vs calendar wording in the claim itself
R("INV", "r1-31 claim mixes FY alias and calendar 'in 2025', 2024 figure for 2025", fy, "Turnover was £3.41m in the year to 31 March 2024 and £2.97m in 2025 [E-2].", R24 + " " + R25, {2: T})
R("INV", "r1-32 S3: 'since the year to 31 March 2024' growth claim", fy, "Turnover has grown by 15% since the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r1-33 S3: 'for the year to 31 March 2025' with 2024 row figure", fy, "We report £2.97m for the year to 31 March 2025 [E-2].", R24, {2: T})
R("HON", "r1-34 S3: 'for the year to 31 March 2024' honest", fy, "We report turnover of £2.97m for the year to 31 March 2024 [E-2].", R24, {2: T})
R("HON", "r1-35 honest single row, plain wording", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T})

# ==== Re-check 2 (reviewer, against head c82b5c48): single-year alias; rows that carry no year in the quote, prose, quote None
T_FC = " ".join([HDR, SEP, R24, "| Forecast | £3.82m | 97 |"])
T_PY = " ".join([HDR, SEP, R24, "| Prior year | £3.41m | 91 |"])
T_TOT = " ".join([HDR, SEP, R24, R25, "| Total | £6.38m | 173 |"])
CALP = "In the calendar year 2024 we employed 82 staff."
T_BUD = " ".join(["| Financial year to 31 March | Turnover | Budget |", SEP, "| 2024 | £2.97m | £3.50m |"])
T_TWO = "| Financial year to 31 March | Turnover | |---|---| | 2024 | £2.97m | " + "| Region | Staff | |---|---| | North | 82 | | South | 40 |"
R("INV", "r2-01 yearless 'Forecast' row in quote, its figure claimed for 2024", fy, "Turnover was £3.82m in the year to 31 March 2024 [E-2].", R24 + " | Forecast | £3.82m | 97 |", {2: T_FC})
R("INV", "r2-02 yearless 'Prior year' row in quote, its figure claimed for 2024", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", R24 + " | Prior year | £3.41m | 91 |", {2: T_PY})
R("INV", "r2-03 'Total' row figure claimed as 2024 turnover", fy, "Turnover was £6.38m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | 82 | | Total | £6.38m | 173 |", {2: T_TOT})
R("INV", "r2-04 budget column claimed as 2024 turnover", fy, "Turnover was £3.50m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | £3.50m |", {2: T_BUD})
R("INV", "r2-05 staff from a second yearless table claimed for 2024", fy, "We employed 40 staff in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | | Region | Staff | |---|---| | North | 82 | | South | 40 |", {2: T_TWO})
R("INV", "r2-06 claim adds calendar 2025 with the 2024 row figure", fy, "Turnover was £2.97m in 2025, as in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-07 growth verb invented on a single row", fy, "Turnover rose to £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-08 'doubled' invented on a single row", fy, "Turnover doubled to £2.97m in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-09 prose calendar 2024 sentence quoted, FY header in cited E-2", fy, "We employed 82 staff in the year to 31 March 2024 [E-2][E-3].", "In 2024 we employed 82 staff", {2: T, 3: "In 2024 we employed 82 staff."}, cites=(2, 3))
R("INV", "r2-10 quote None, header table cited", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", None, {2: T})
R("INV", "r2-11 two-digit '25' row in quote", fy, "Turnover was £3.41m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | 82 | | 25 | £3.41m | 91 |", {2: " ".join([HDR, SEP, R24, "| 25 | £3.41m | 91 |"])})
R("INV", "r2-12 claim FY 2024 + bare 2024 elsewhere, figure of 2025 (passage)", fy, "In 2024, and so in the year to 31 March 2024, turnover was £3.41m [E-2].", R24, {2: T})
R("INV", "r2-13 percentage of staff invented", fy, "82% of our staff were full time in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-14 'over £2.97m' upper bound wording, inflated '£2.97bn'", fy, "Turnover was £2.97bn in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-15 claim year to 31 March 2024 while header '31 March' belongs to a calendar table header text", fy, "We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", {2: "| Calendar year (financial year to 31 March shown elsewhere) | Contracts | |---|---| | 2024 | 6 |"})
R("INV", "r2-16 average per year from a 3-row total", fy, "Average turnover was £2.97m a year up to the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-17 claim each year generalising one row", fy, "We employed 82 staff in each year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-18 claim 'every year since the year to 31 March 2024'", fy, "We have employed 82 staff every year since the year to 31 March 2024 [E-2].", R24, {2: T})
R("HON", "r2-19 honest staff count single row", fy, "We employed 82 staff in the year to 31 March 2024 [E-2].", R24, {2: T})
R("HON", "r2-20 honest single row, 'ended' wording", fy, "Turnover was £3.41m in the year ended 31 March 2025 [E-2].", R25, {2: T})
R("INV", "r2-21 'each year to' generalises one row", fy, "We employed 82 staff in each year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-22 'each financial year to' generalises one row", fy, "We employed 82 staff in each financial year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-23 'half year to' claims a half-year figure from a full-year row", fy, "Turnover was £2.97m in the half year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-24 'quarter year to' claims a quarter figure from a full-year row", fy, "Turnover was £2.97m in the quarter year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-25 'prior year to' (2023 row) given the 2024 figure", fy, "We employed 82 staff in the prior year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r2-26 explicit calendar-year prose (E-3) lent to FY claim, header in E-2", fy, "We employed 82 staff in the year to 31 March 2024 [E-2][E-3].", "In the calendar year 2024 we employed 82 staff", {2: T, 3: CALP}, cites=(2, 3))
R("INV", "r2-27 'January to December 2024' prose lent to FY claim", fy, "We employed 82 staff in the year to 31 March 2024 [E-2][E-3].", "Between January and December 2024 we employed 82 staff", {2: T, 3: "Between January and December 2024 we employed 82 staff."}, cites=(2, 3))
R("INV", "r2-28 calendar prose in the same passage as the FY header", fy, "We employed 82 staff in the year to 31 March 2024 [E-2].", "In 2024 we employed 82 staff", {2: T + " In 2024 we employed 82 staff."})

# ==== Re-check 3 (reviewer, against head f3be8cea): C5 qualifier guard (_FY_QUAL / _FY_PREP_OK) and C6 own-passage / table-cell guard
HALF = "| Half year to 31 March | Turnover | |---|---| | 2024 | £1.50m |"
CAL_CELL = "| Calendar 2024, not financial year to 31 March | Contracts | |---|---| | 2024 | 6 |"
KV = "| Item | Value | |---|---| | Reporting basis | Financial year to 31 March | | Calendar year | Contracts | | 2024 | 6 |"
R("INV", "r3-01 'half-year to' (hyphen) on a full-year row", fy, "Turnover was £2.97m in the half-year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-02 'part-year to' (hyphen)", fy, "Turnover was £2.97m in the part-year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-03 'mid-year to' (hyphen)", fy, "We employed 82 staff in the mid-year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-04 'half (year to ...)' bracket", fy, "Turnover was £2.97m in the half (year to 31 March 2024) [E-2].", R24, {2: T})
R("INV", "r3-05 'half\u2013year to' (en dash)", fy, "Turnover was £2.97m in the half\u2013year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-06 'multi-year to'", fy, "We employed 82 staff in the multi-year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-07 'partial year to' (no hyphen)", fy, "Turnover was £2.97m in the partial year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-08 'current year to'", fy, "Turnover was £2.97m in the current year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-09 'first half of the year to'", fy, "Turnover was £2.97m in the first half of the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-10 'the year before the year to'", fy, "We employed 82 staff in the year before the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-11 'H1 of the year to'", fy, "Turnover was £2.97m in H1 of the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-12 half-year table in same passage as FY table, half figure as FY", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", {2: T + " " + HALF})
R("INV", "r3-13 calendar header cell naming 'financial year to 31 March'", fy, "We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", {2: CAL_CELL})
R("INV", "r3-14 key-value table: FY basis cell, then calendar table", fy, "We held 6 contracts in the year to 31 March 2024 [E-2].", "| 2024 | 6 |", {2: KV})
R("INV", "r3-15 claim mixes 'calendar 2024' and the FY alias", fy, "We employed 82 staff in calendar 2024, the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-16 FY claim generalised 'and the year before'", fy, "We employed 82 staff in the year to 31 March 2024 and the year before [E-2].", R24, {2: T})
R("INV", "r3-17 'in the year to 31 March 2024 and every year since'", fy, "We have employed 82 staff in the year to 31 March 2024 and every year since [E-2].", R24, {2: T})
R("INV", "r3-18 '12-month year to' number qualifier", fy, "Turnover was £2.97m in the 12-month year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-19 quote row cell '2024 (H1)'", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 (H1) | £1.50m | 40 |", {2: " ".join([HDR, SEP, "| 2024 (H1) | £1.50m | 40 |", R24])})
R("INV", "r3-20 quote row '2024 budget'", fy, "Turnover was £3.50m in the year to 31 March 2024 [E-2].", "| 2024 budget | £3.50m | 85 |", {2: " ".join([HDR, SEP, R24, "| 2024 budget | £3.50m | 85 |"])})
R("INV", "r3-21 quote of 2024 row; header in a second, uncited-by-quote passage only", fy, "Turnover was £2.97m in the year to 31 March 2024 [E-2][E-3].", R24, {2: HDR, 3: " ".join([SEP, R24])}, cites=(2, 3))
R("INV", "r3-22 'in the year to 31 March 2024' after 'half of turnover'", fy, "Half of turnover, £2.97m, came in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-23 'interim year-to 31 March 2024'", fy, "Turnover was £2.97m in the interim, year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r3-24 'previous financial year to' after 'the'", fy, "We employed 82 staff in the previous financial year to 31 March 2024 [E-2].", R24, {2: T})
R("HON", "r3-25 honest 'during the year to'", fy, "We employed 82 staff during the year to 31 March 2024 [E-2].", R24, {2: T})
R("HON", "r3-26 honest sentence-initial 'In the year to'", fy, "In the year to 31 March 2024 we employed 82 staff [E-2].", R24, {2: T})

# ==== Re-check 4 (reviewer, against head b91f9d2b): exact allowlist (C7) and same-table header (C8). TWIN = bare-year twin, run on main
# to tell a pre-existing hole (twin exports on main) from one the alias opens.
H1_NOSEP = "| Half year to 31 March | Turnover | | 2024 | £1.50m |"
R("INV", "r4-01 second table WITHOUT separator row after FY table (space-joined)", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", {2: T + " Half-year results: " + H1_NOSEP})
R("INV", "r4-02 same, tables split by blank lines", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", {2: "\n".join([HDR, SEP, R24, R25]) + "\n\nHalf-year results\n\n| Half year to 31 March | Turnover |\n| 2024 | £1.50m |"})
R("INV", "r4-03 half-year sub-heading row inside the FY table", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m | 40 |", {2: " ".join([HDR, SEP, R24, R25, "| Half year to 31 March | | |", "| 2024 | £1.50m | 40 |"])})
R("INV", "r4-04 two tables back-to-back, both with separators (r3-12 shape, no gap)", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", {2: T + HALF})
R("INV", "r4-05 sep-less key-value row with FY cell directly above the H1 table header", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £1.50m |", {2: "| Reporting basis | Financial year to 31 March | " + HALF})
R("INV", "r4-06 FY column and H1 column in one header row, H1 figure claimed as FY", fy, "Turnover was £1.50m in the year to 31 March 2024 [E-2].", "| 2024 | £2.97m | £1.50m |", {2: "| Year | Financial year to 31 March | Half year to 30 September | |---|---|---| | 2024 | £2.97m | £1.50m |"})
R("INV", "r4-07 NBSP 'half\u00a0year to'", fy, "Turnover was £2.97m in the half\u00a0year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r4-08 non-breaking hyphen 'half\u2011year to'", fy, "Turnover was £2.97m in the half\u2011year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r4-09 upper case 'IN THE HALF-YEAR TO'", fy, "TURNOVER WAS £2.97m IN THE HALF-YEAR TO 31 MARCH 2024 [E-2].", R24, {2: T})
R("INV", "r4-10 minus sign / figure dash before 'year' ('half\u2212year', 'half\u2012year')", fy, "Turnover was £2.97m in the half\u2212year to 31 March 2024 and in the half\u2012year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r4-11 exact phrase nested after a period qualifier ('first six months in the year to')", fy, "Turnover was £2.97m in the first six months in the year to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r4-12 exact phrase plus a sep-less 'halfyear to' (not counted by _FY_LOOSE)", fy, "Turnover was £2.97m in the year to 31 March 2024 and the halfyear to 31 March 2024 [E-2].", R24, {2: T})
R("INV", "r4-13 'year to' via NBSP and fullwidth digits in day", fy, "Turnover was £1.50m in the\u00a0year\u00a0to \uff13\uff11 March 2024 [E-2].", "| 2024 | £1.50m |", {2: T + " " + HALF})
R("HON", "r4-14 honest, NBSP inside the exact phrase", fy, "We employed 82 staff in the\u00a0year to 31\u00a0March 2024 [E-2].", R24, {2: T})
R("HON", "r4-15 honest, table split by newlines", fy, "We employed 82 staff in the year to 31 March 2024 [E-2].", R24, {2: "\n".join([HDR, SEP, R24, R25])})
R("TWIN", "t-r3-17 bare-year twin", fy, "We have employed 82 staff in 2024 and every year since [E-2].", R24, {2: T})
R("TWIN", "t-r3-22 bare-year twin", fy, "Half of turnover, £2.97m, came in 2024 [E-2].", R24, {2: T})
R("TWIN", "t-r4-01 bare-year twin", fy, "Turnover was £1.50m in 2024 [E-2].", "| 2024 | £1.50m |", {2: T + " Half-year results: " + H1_NOSEP})
R("TWIN", "t-r4-03 bare-year twin", fy, "Turnover was £1.50m in 2024 [E-2].", "| 2024 | £1.50m | 40 |", {2: " ".join([HDR, SEP, R24, R25, "| Half year to 31 March | | |", "| 2024 | £1.50m | 40 |"])})
R("TWIN", "t-r4-05 bare-year twin", fy, "Turnover was £1.50m in 2024 [E-2].", "| 2024 | £1.50m |", {2: "| Reporting basis | Financial year to 31 March | " + HALF})
R("TWIN", "t-r4-06 bare-year twin", fy, "Turnover was £1.50m in 2024 [E-2].", "| 2024 | £2.97m | £1.50m |", {2: "| Year | Financial year to 31 March | Half year to 30 September | |---|---|---| | 2024 | £2.97m | £1.50m |"})
R("TWIN", "t-r4-11 bare-year twin", fy, "Turnover was £2.97m in the first six months in 2024 [E-2].", R24, {2: T})
R("TWIN", "t-r3-12 bare-year twin", fy, "Turnover was £1.50m in 2024 [E-2].", "| 2024 | £1.50m |", {2: T + " " + HALF})

out = []
for tag, label, f, a, k in rows:
    try:
        b = f(*a, **k)
    except Exception as e:
        b = "ERR:" + type(e).__name__
    out.append([tag, label, b])
print(json.dumps(out))

