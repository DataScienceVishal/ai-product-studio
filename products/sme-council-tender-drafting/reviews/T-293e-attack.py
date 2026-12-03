"""T-293e reviewer attacks on branch head 99db97dd: (1) the FY header alias (_fy_header_alias), (2) the widened fact-free intent
vocabulary (_FF_VERB phase/plan/agree, _FF_OBJ transition, conversation shape, "how best to" strip).
Tags: INV = invented claim (must block), EDGE = arguable, HON = honest (should export). Every example is invented here; offline, no model call.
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

out = []
for tag, label, f, a, k in rows:
    try:
        b = f(*a, **k)
    except Exception as e:
        b = "ERR:" + type(e).__name__
    out.append([tag, label, b])
print(json.dumps(out))
