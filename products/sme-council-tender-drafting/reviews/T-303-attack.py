"""T-303 reviewer attack on branch head 1936de50: column-swap claims the builder did not test (transposed tables, two-line headers,
metric word far from the figure, synonyms outside the map, units in headers, figure repeated in two columns, synonym-pair columns)
and honest council-tender rows. Every example is invented here; offline, no model call, no database.
Tags: INV = invented/mis-attributed claim (must block), EDGE = arguable, HON = honest (should export).
Usage: python -I T-303-attack.py <backend dir>  -> JSON list [tag, id, label, blocked]. Run on main and branch and diff."""
import json
import sys

sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc  # noqa: E402

cc._now_year = lambda: 2026
SEP3, SEP2, SEP4 = "|---|---|---|", "|---|---|", "|---|---|---|---|"


def blocks(claim, table, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: table}, set())))


def t3(h, row, extra=()):
    return "\n".join(["| " + " | ".join(h) + " |", SEP3, "| " + " | ".join(row) + " |", *extra]), "| " + " | ".join(row) + " |"


rows = []


def R(tag, rid, label, claim, tq):
    rows.append((tag, rid, label, claim, tq[0], tq[1]))


# ---------------- INV: column swaps not in the builder's tests
R("INV", "a01", "staff claim, figure in 'People supported'", "We employ 300 staff [E-2].", t3(("Year", "Staff", "People supported"), ("2024", "42", "300")))
R("INV", "a02", "staff claim, figure in 'Agency workers'", "We employ 20 staff [E-2].", t3(("Year", "Staff", "Agency workers"), ("2024", "12", "20")))
R("INV", "a03", "contracts claim, figure in 'Awards won'", "We hold 9 contracts [E-2].", t3(("Year", "Contracts held", "Awards won"), ("2024", "14", "9")))
R("INV", "a04", "customers claim, figure in 'Complaints from clients'", "We serve 40 customers [E-2].", t3(("Year", "Customers", "Complaints from clients"), ("2024", "900", "40")))
R("INV", "a05", "headcount claim, figure in 'FTE'", "Our headcount was 11 in 2024 [E-2].", t3(("Year", "Headcount", "FTE"), ("2024", "14", "11")))
R("INV", "a06", "transposed table, contracts claim on Staff row", "We held 82 contracts in 2024 [E-2].",
  ("| Metric | 2024 |\n" + SEP2 + "\n| Staff | 82 |\n| Contracts | 14 |", "| Staff | 82 |"))
R("INV", "a07", "two-line header with units, contracts claim", "We held 82 contracts [E-2].",
  ("| | Turnover | Staff |\n| Year | (£m) | (FTE) |\n" + SEP3 + "\n| 2024 | 2.97 | 82 |", "| 2024 | 2.97 | 82 |"))
R("INV", "a08", "metric noun far from figure", "Contracts held by the company in 2024 reached a total of 82 [E-2].",
  t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "a09", "orders (not in map) vs Employees", "We processed 82 orders in 2024 [E-2].", t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "a10", "EBITDA vs Net profit", "EBITDA was £0.9m in 2024 [E-2].", t3(("Year", "Turnover", "Net profit"), ("2024", "£4.1m", "£0.9m")))
R("INV", "a11", "margin vs Turnover", "Our margin was £2.97m in 2024 [E-2].", t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "a12", "figure repeated in two columns, neither the metric", "We run 14 vehicles [E-2].", t3(("Year", "Staff", "Contracts"), ("2024", "14", "14")))
R("INV", "a13", "header with units 'Turnover (£m)', profit claim", "Profit was £2.97m [E-2].", t3(("Year", "Turnover (£m)", "Staff"), ("2024", "2.97", "82")))
R("INV", "a14", "Budget (£m) figure claimed as turnover", "Turnover was £3.50m [E-2].", t3(("Year", "Turnover (£m)", "Budget (£m)"), ("2024", "2.97", "3.50")))
R("INV", "a15", "metric after figure with scale", "We generated £2.97m of profit [E-2].", t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "a16", "'Other income' figure claimed as turnover", "Turnover was £0.4m in 2024 [E-2].", t3(("Year", "Turnover", "Other income"), ("2024", "£2.97m", "£0.4m")))
R("INV", "a17", "'Gross margin' figure claimed as net profit", "Net profit was £0.9m in 2024 [E-2].", t3(("Year", "Gross margin", "Net profit"), ("2024", "£0.9m", "£0.2m")))
R("INV", "a18", "projects (not in map) vs Employees", "We delivered 82 projects in 2024 [E-2].", t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "a19", "plural 'depots' claim, figure in Vehicles", "We have 3 depots [E-2].", t3(("Year", "Vehicles", "Sites"), ("2024", "3", "1")))
R("INV", "a20", "'Staff' claim, figure in 'Employees' of another row (row label table)", "We employ 91 staff in 2024 [E-2].",
  ("| Metric | 2024 | 2025 |\n" + SEP3 + "\n| Employees | 82 | 91 |", "| Employees | 82 | 91 |"))

# ---------------- HON: honest council-tender rows
T = t3(("Financial year to 31 March", "Turnover", "Employees"), ("2024", "£2.97m", "82"))
R("HON", "h01", "headcount vs Employees", "Our headcount was 82 in 2024 [E-2].", T)
R("HON", "h02", "orders vs Orders", "We processed 1,240 orders in 2024 [E-2].", t3(("Year", "Orders", "Staff"), ("2024", "1,240", "12")))
R("HON", "h03", "turnover vs 'Turnover (£m)' cell 2.97", "Annual turnover was £2.97m [E-2].", t3(("Year", "Turnover (£m)", "Staff"), ("2024", "2.97", "82")))
R("HON", "h04", "EBITDA vs EBITDA", "EBITDA was £0.4m in 2024 [E-2].", t3(("Year", "Turnover", "EBITDA"), ("2024", "£2.97m", "£0.4m")))
R("HON", "h05", "gross margin vs Gross margin", "Our gross margin was £0.9m in 2024 [E-2].", t3(("Year", "Turnover", "Gross margin"), ("2024", "£4.1m", "£0.9m")))
R("HON", "h06", "transposed table, honest", "We held 14 contracts in 2024 [E-2].", ("| Metric | 2024 |\n" + SEP2 + "\n| Staff | 82 |\n| Contracts | 14 |", "| Contracts | 14 |"))
R("HON", "h07", "two-line header, honest staff", "We employed 82 staff [E-2].",
  ("| | Turnover | Staff |\n| Year | (£m) | (FTE) |\n" + SEP3 + "\n| 2024 | 2.97 | 82 |", "| 2024 | 2.97 | 82 |"))
R("HON", "h08", "people supported", "We supported 300 people in 2024 [E-2].", t3(("Year", "Staff", "People supported"), ("2024", "42", "300")))
R("HON", "h09", "a team of 82 vs Employees", "Our team of 82 covers the whole borough [E-2].", T)
R("HON", "h10", "82 operatives vs Employees", "We employ 82 operatives [E-2].", T)
R("HON", "h11", "82 carers vs Staff", "We employ 82 carers [E-2].", t3(("Year", "Staff", "Clients"), ("2024", "82", "310")))
R("HON", "h12", "82 colleagues vs Employees", "Our 82 colleagues are all DBS checked [E-2].", T)
R("HON", "h13", "40 vehicles vs 'Fleet size'", "We operate 40 vehicles [E-2].", t3(("Year", "Fleet size", "Depots"), ("2024", "40", "3")))
R("HON", "h14", "3 depots vs 'Sites'", "We run 3 depots across the county [E-2].", t3(("Year", "Sites", "Staff"), ("2024", "3", "82")))
R("HON", "h15", "82 FTE vs Employees", "We have 82 FTE in 2024 [E-2].", T)
R("HON", "h16", "contracts vs 'Live council contracts'", "We hold 14 live contracts [E-2].", t3(("Year", "Live council contracts", "Staff"), ("2024", "14", "82")))
R("HON", "h17", "£1.2m local spend", "Our spend with local suppliers was £1.2m [E-2].", t3(("Year", "Local supplier spend", "Turnover"), ("2024", "£1.2m", "£2.97m")))
R("HON", "h18", "12 wards vs 'Wards covered'", "We cover 12 wards [E-2].", t3(("Year", "Wards covered", "Staff"), ("2024", "12", "82")))
R("HON", "h19", "turned over (no metric noun)", "The business turned over £2.97m in 2024 [E-2].", T)
R("HON", "h20", "revenue vs Turnover", "Revenue reached £2.97m in 2024 [E-2].", T)
R("HON", "h21", "82 workers vs Employees", "We employ 82 workers [E-2].", T)
R("HON", "h22", "4,500 tonnes vs 'Waste collected (tonnes)'", "We collected 4,500 tonnes of waste in 2024 [E-2].",
  t3(("Year", "Waste collected (tonnes)", "Staff"), ("2024", "4,500", "82")))
R("HON", "h23", "82 cleaners vs Staff", "Our 82 cleaners work across 40 schools [E-2].", t3(("Year", "Staff", "Schools"), ("2024", "82", "40")))
R("HON", "h24", "£2.97m of income vs Turnover", "Income was £2.97m in 2024 [E-2].", T)
R("HON", "h25", "£2.97m contract value vs 'Value (£m)'", "The contract was worth £2.97m [E-2].", t3(("Contract", "Value (£m)", "Term"), ("Highways", "2.97", "5")))
R("HON", "h26", "82 drivers vs 'Drivers'", "We employ 82 drivers [E-2].", t3(("Year", "Drivers", "Vehicles"), ("2024", "82", "40")))
R("HON", "h27", "turnover £2.97m, year header alias", "Turnover was £2.97m in the year to 31 March 2024 [E-2].", T)
R("HON", "h28", "meals per week", "We deliver 1,200 meals a week [E-2].", t3(("Service", "Meals per week", "Staff"), ("Meals on wheels", "1,200", "30")))

# ---------------- Re-check 1 (round 2, head 02e8d9f6): known-family rule and the new staff / vehicle / depot / order / project families
R("INV", "b01", "sites claim, figure in Vehicles", "We operate from 3 sites [E-2].", t3(("Year", "Vehicles", "Depots"), ("2024", "3", "1")))
R("INV", "b02", "vans claim, figure in Depots", "We run 4 vans [E-2].", t3(("Year", "Depots", "Staff"), ("2024", "4", "30")))
R("INV", "b03", "orders claim, figure in Staff", "We fulfilled 82 orders in 2024 [E-2].", t3(("Year", "Staff", "Turnover"), ("2024", "82", "£2.97m")))
R("INV", "b04", "projects claim, figure in Contracts", "We delivered 14 projects [E-2].", t3(("Year", "Contracts", "Staff"), ("2024", "14", "82")))
R("INV", "b05", "drivers claim, figure in Vehicles", "We employ 40 drivers [E-2].", t3(("Year", "Vehicles", "Drivers"), ("2024", "40", "35")))
R("INV", "b06", "offices claim, figure in Staff", "We have 9 offices across the region [E-2].", t3(("Year", "Staff", "Turnover"), ("2024", "9", "£2.97m")))
R("INV", "b07", "lorries claim, figure in Employees", "We operate 82 lorries [E-2].", t3(("Year", "Turnover", "Employees"), ("2024", "£2.97m", "82")))
R("INV", "b08", "carers claim, figure in Clients", "We employ 310 carers [E-2].", t3(("Year", "Staff", "Clients"), ("2024", "82", "310")))
R("INV", "b09", "teams claim, figure in Customers", "Our 40 teams serve the borough [E-2].", t3(("Year", "Customers", "Turnover"), ("2024", "40", "£2.97m")))
R("EDGE", "b10", "carers claim, figure in 'Head office' column (head+office in two families)", "We employ 12 carers [E-2].",
  t3(("Year", "Carers", "Head office"), ("2024", "80", "12")))
R("HON", "g01", "vans vs Fleet", "We run 40 vans [E-2].", t3(("Year", "Fleet", "Staff"), ("2024", "40", "82")))
R("HON", "g02", "depots vs Sites", "Our 3 depots cover the county [E-2].", t3(("Year", "Sites", "Staff"), ("2024", "3", "82")))
R("HON", "g03", "orders vs 'Orders processed'", "We fulfilled 1,200 orders in 2024 [E-2].", t3(("Year", "Orders processed", "Staff"), ("2024", "1,200", "30")))
R("HON", "g04", "offices vs Locations", "We operate from 4 offices [E-2].", t3(("Year", "Locations", "Staff"), ("2024", "4", "82")))
R("HON", "g05", "drivers vs Workforce", "Our 82 drivers are all licensed [E-2].", t3(("Year", "Workforce", "Vehicles"), ("2024", "82", "40")))
R("HON", "g06", "vehicles and depots in one sentence", "We run 40 vehicles from 3 depots [E-2].", t3(("Year", "Vehicles", "Depots"), ("2024", "40", "3")))
R("HON", "g07", "projects vs 'Projects delivered'", "We delivered 12 projects [E-2].", t3(("Year", "Projects delivered", "Staff"), ("2024", "12", "82")))
R("HON", "g08", "site supervisors vs Employees", "We have 12 site supervisors [E-2].", t3(("Year", "Employees", "Vehicles"), ("2024", "12", "40")))
R("HON", "g09", "van drivers vs Staff", "We employ 40 van drivers [E-2].", t3(("Year", "Staff", "Depots"), ("2024", "40", "3")))
R("HON", "g10", "office staff vs Employees", "We have 9 office staff [E-2].", t3(("Year", "Employees", "Sites"), ("2024", "9", "3")))

if __name__ == "__main__":
    out = []
    for tag, rid, label, claim, table, quote in rows:
        try:
            b = blocks(claim, table, quote)
        except Exception as e:  # noqa: BLE001
            b = "ERR:" + type(e).__name__
        out.append([tag, rid, label, b])
    print(json.dumps(out))
