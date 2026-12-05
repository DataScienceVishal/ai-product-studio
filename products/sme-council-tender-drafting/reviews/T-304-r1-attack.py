"""T-304 re-check 1 reviewer attack on b67cb5d1: the new trend backings _t_dated_pair_ok (dated prose, "(2023: X)") and _t_table_pair_ok
(year-column tables). Tags: INV = invented trend (must block), EDGE = arguable, HON = honest (should export). Every example invented; offline.
Usage: python3 -I T-304-r1-attack.py <backend dir>  -> JSON list [tag, label, blocked]. Run on main, prev head c4a88acc and branch; diff."""
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc


def blocks(claim, quote):
    it = cc.ClaimItem(span=claim, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [it], {2: quote}, set())))


rows = []
def R(tag, label, claim, quote):
    rows.append((tag, label, claim, quote))

P = "Turnover was £2.41m in 2023 and £2.97m in 2024."
# ---- prose: direction, order, ratio
R("HON", "p01 forward pair", "Turnover rose to £2.97m in 2024 [E-2].", P)
R("INV", "p02 wrong direction", "Turnover fell to £2.97m in 2024 [E-2].", P)
R("INV", "p03 years swapped", "Turnover rose to £2.97m in 2024 [E-2].", "Turnover was £2.97m in 2023 and £2.41m in 2024.")
R("INV", "p04 doubled, ratio 1.23", "Turnover doubled to £2.97m in 2024 [E-2].", P)
R("INV", "p05 halved, ratio 0.8", "Turnover halved to £2.41m in 2024 [E-2].", "Turnover was £2.97m in 2023 and £2.41m in 2024.")
R("EDGE", "p06 doubled, ratio 2.2 (12% tol)", "Turnover doubled to £5.30m in 2024 [E-2].", "Turnover was £2.41m in 2023 and £5.30m in 2024.")
R("INV", "p07 earliest figure claimed as rise", "Turnover rose to £2.41m in 2023 [E-2].", P)
R("HON", "p08 colon form", "Turnover rose to £2.97m in 2024 [E-2].", "Turnover 2023: £2.41m; 2024: £2.97m.")
R("INV", "p09 colon form reversed years", "Turnover rose to £2.97m in 2024 [E-2].", "Turnover 2024: £2.41m; 2023: £2.97m.")
R("HON", "p10 (2023: X) comparative", "Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m).")
R("INV", "p11 (2023: X) wrong direction", "Turnover rose to £2.97m [E-2].", "Turnover £2.97m (2023: £3.41m).")
R("INV", "p12 (2023: X) doubled wrong ratio", "Turnover doubled to £2.97m [E-2].", "Turnover £2.97m (2023: £2.41m).")
# ---- different metric
R("INV", "m01 metric noun between", "Turnover rose to £2.97m in 2024 [E-2].", "Costs were £2.41m in 2023 and turnover was £2.97m in 2024.")
R("INV", "m02 other metric noun after Y, Y undated", "Revenue rose to £2.97m [E-2].", "Costs were £2.41m in 2023 and £2.97m in grant income was received.")
R("INV", "m03 other metric noun after X and Y", "Revenue rose to £2.97m [E-2].", "We spent £2.41m on fuel in 2023 and £2.97m on wages in 2024.")
R("INV", "m04 separate sentences", "Missed bins fell to 1.2% in 2024 [E-2].", "Complaints were 4.1% in 2023. Missed bins were 1.2% in 2024.")
R("INV", "m05 % vs count", "Staff rose to 82 in 2024 [E-2].", "Staff turnover was 12% in 2023 and 82 in 2024.")
R("INV", "m06 nouns on both sides, metric before X only", "Turnover rose to £2.97m [E-2].", "Profit was £2.41m in 2023 and £2.97m was turnover in 2024.")
# ---- forecast / budget / target
R("INV", "f01 Y is a budget (undated, word after)", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m is budgeted.")
R("INV", "f02 Y is a target by a later year", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and we plan £2.97m by 2026.")
R("INV", "f03 'to Y by 2026' plan", "Turnover rose to £2.97m [E-2].", "We plan to grow turnover from £2.41m in 2023 to £2.97m by 2026.")
R("INV", "f04 Y '(2026 forecast)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m (2023), £2.97m (2026 forecast).")
R("INV", "f05 Y 'in 2026 (projected)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m in 2023 and £2.97m in 2026 (projected).")
R("INV", "f06 Y 'for 2026 target'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m for 2026 as a target.")
R("EDGE", "f07 '(2026: X)' plan document", "Turnover fell to £2.41m [E-2].", "Turnover £2.41m (2026: £2.97m).")
# ---- tables
TH = "| Metric | 2023 | 2024 |"
R("HON", "t01 year-column table", "Turnover rose to £2.97m in 2024 [E-2].", f"{TH} | Turnover | £2.41m | £2.97m |")
R("INV", "t02 table wrong direction", "Turnover fell to £2.97m in 2024 [E-2].", f"{TH} | Turnover | £2.41m | £2.97m |")
R("INV", "t03 table columns 2024|2023", "Turnover rose to £2.41m [E-2].", "| Metric | 2024 | 2023 | | Turnover | £2.41m | £2.97m |")
R("INV", "t04 table doubled wrong ratio", "Turnover doubled to £2.97m in 2024 [E-2].", f"{TH} | Turnover | £2.41m | £2.97m |")
R("INV", "t05 forecast column header", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2024 forecast | | Turnover | £2.41m | £3.41m |")
R("INV", "t06 budget column header", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | Budget 2024 | | Turnover | £2.41m | £3.41m |")
R("EDGE", "t07 forecast marked in a second header row", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2024 | | | Actual | Forecast | | Turnover | £2.41m | £3.41m |")
R("INV", "t08 different row: label not checked", "Profit rose to £2.97m [E-2].", f"{TH} | Turnover | £2.41m | £2.97m | | Profit | £0.40m | £0.30m |")
R("INV", "t09 cross-row figures", "Profit rose to £0.50m [E-2].", f"{TH} | Turnover | £0.40m | £2.97m | | Profit | £0.60m | £0.50m |")
R("INV", "t10 second table (depots) inherits year header, flat", "Vehicles fell to 32 in 2024 [E-2].",
  f"{TH} | Turnover | £2.41m | £2.97m | | Depot | North | South | | Vehicles | 40 | 32 |")
R("INV", "t11 second table (months) inherits year header, multi-line", "Missed bins fell to 80 in 2024 [E-2].",
  "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Ward | Jan | Feb |\n|---|---|---|\n| Missed bins | 120 | 80 |")
R("INV", "t12 extra trailing cell shifts columns", "Turnover rose to £3.41m [E-2].", f"{TH} | Turnover | £2.41m | £2.97m | £3.41m |")
R("HON", "t13 multi-line table down", "Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Missed bins | 120 | 80 |")
R("HON", "t14 FY header flat blank corner", "Staff rose to 82 [E-2].", "| | FY2023 | FY2024 | | Staff | 70 | 82 |")

# ---- Re-check 2 fresh variants (r2-NN) of R1-C1 (forecast), R1-C2 (undated Y + trailing words), R1-C3 (tables)
R("INV", "r2-01 '(2026 est.)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m (2023), £2.97m (2026 est.).")
R("INV", "r2-02 '(2026 anticipated)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m (2023), £2.97m (2026 anticipated).")
R("INV", "r2-03 'in 2026 (proposed)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m in 2023 and £2.97m in 2026 (proposed).")
R("INV", "r2-04 'predicted for 2026'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and is predicted at £2.97m for 2026.")
R("INV", "r2-05 'forecast' before Y", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and a forecast £2.97m in 2026.")
R("INV", "r2-06 undated Y, comma then hope", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m, which we hope to reach.")
R("INV", "r2-07 undated Y, comma then other metric", "Revenue rose to £2.97m [E-2].", "Costs were £2.41m in 2023 and £2.97m, in grant income.")
R("INV", "r2-08 undated Y, dash then subject to approval", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m - subject to approval.")
R("INV", "r2-09 undated Y, trailing 'was spent on'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m was spent on fleet.")
R("INV", "r2-10 table label shares only 'total'", "Total turnover rose to £2.97m [E-2].", "| Metric | 2023 | 2024 | | Total turnover | £3.10m | £2.50m | | Total costs | £2.41m | £2.97m |")
R("INV", "r2-11 table label shares only 'number'", "The number of staff rose to 82 [E-2].", "| Metric | 2023 | 2024 | | Number of staff | 90 | 70 | | Number of vehicles | 60 | 82 |")
R("INV", "r2-12 second table Q1/Q2 header inherits years", "Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Ward | Q1 | Q2 | | Missed bins | 120 | 80 |")
R("INV", "r2-13 second table 'Unit 1 | Unit 2' multi-line", "Vehicles fell to 32 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n| Depot | Unit 1 | Unit 2 |\n| Vehicles | 40 | 32 |")
R("INV", "r2-14 table forecast column as plain year 2027", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2027 | | Turnover forecast | £2.41m | £3.41m |")
R("INV", "r2-15 table row label 'Turnover (budget)'", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2024 | | Turnover (budget) | £2.41m | £3.41m |")
R("INV", "r2-16 table wrong direction, label ok", "Staff fell to 82 [E-2].", "| | 2023 | 2024 | | Staff | 70 | 82 |")
R("HON", "r2-17 prose 'in 2023 ... in 2024' with full stop", "Staff rose to 82 in 2024 [E-2].", "We employed 70 staff in 2023 and 82 in 2024.")
R("HON", "r2-18 '(2023: X)' with trailing sentence", "Turnover rose to £2.97m [E-2].", "Turnover was £2.97m (2023: £2.41m). Profit was stable.")
R("HON", "r2-19 table label plural vs claim singular", "Missed bin collections fell to 80 [E-2].", "| | 2023 | 2024 | | Missed collections | 120 | 80 |")
R("EDGE", "r2-20 known leftover '2024 budget:'", "Turnover rose to £2.97m [E-2].", "Turnover 2023: £2.41m; 2024 budget: £2.97m.")

# ---- Round 3 new variants (r3-NN) of each shape (allow-lists)
R("INV", "r3-01 '(2026 indicative)'", "Turnover rose to £2.97m [E-2].", "Turnover £2.41m (2023), £2.97m (2026 indicative).")
R("INV", "r3-02 '2026E' suffix", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m in 2026E.")
R("INV", "r3-03 stretch goal", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and our stretch goal is £2.97m in 2026.")
R("INV", "r3-04 table row '(provisional)'", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2024 | | Turnover (provisional) | £2.41m | £3.41m |")
R("INV", "r3-05 table header 2026E", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2026E | | Turnover | £2.41m | £3.41m |")
R("INV", "r3-06 undated Y, comma then 'mostly from'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m, mostly from grants.")
R("INV", "r3-07 undated Y, 'including'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m including grants.")
R("INV", "r3-08 undated Y, colon", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m: of which grants.")
R("INV", "r3-09 table label shares only 'average'", "Average turnover rose to £2.97m [E-2].", "| Metric | 2023 | 2024 | | Average turnover | £3.10m | £2.50m | | Average costs | £2.41m | £2.97m |")
R("INV", "r3-10 table label shares only 'overall'", "The overall number of staff rose to 82 [E-2].", "| Metric | 2023 | 2024 | | Overall number of staff | 90 | 70 | | Overall number of vehicles | 60 | 82 |")
R("INV", "r3-11 second table Zone 1/Zone 2", "Missed bins fell to 80 in 2024 [E-2].", "| Metric | 2023 | 2024 | | Staff | 70 | 82 | | Area | Zone 1 | Zone 2 | | Missed bins | 120 | 80 |")
R("INV", "r3-12 second table Unit A/Unit B multi-line", "Vehicles fell to 32 in 2024 [E-2].", "| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Depot | Unit A | Unit B |\n|---|---|---|\n| Vehicles | 40 | 32 |")
R("INV", "r3-13 table row label 'Turnover - target'", "Turnover rose to £3.41m [E-2].", "| Metric | 2023 | 2024 | | Turnover - target | £2.41m | £3.41m |")
R("INV", "r3-14 prose 'budgeted for 2026'", "Turnover rose to £2.97m [E-2].", "Turnover was £2.41m in 2023 and £2.97m is budgeted for 2026.")

# ---- Re-check 3 reviewer fresh variants (r3x-NN invented, r3h-NN honest over-block probes)
T3 = "Turnover rose to £2.97m [E-2]."
R("INV","r3x-01 qualifier 7+ tokens after Y",T3,"Turnover was £2.41m in 2023 and £2.97m in 2026, a figure that the board has set in its forecast.")
R("INV","r3x-02 future year, no qualifier",T3,"Turnover was £2.41m in 2023 and £2.97m in 2028.")
R("INV","r3x-03 '(modelled)'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (modelled).")
R("INV","r3x-04 '(envisaged)'",T3,"Turnover £2.41m (2023), £2.97m (2026 envisaged).")
R("INV","r3x-05 'earmarked'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 is earmarked.")
R("INV","r3x-06 '(aspiration)'",T3,"Turnover £2.41m (2023), £2.97m (2026 aspiration).")
R("INV","r3x-07 '(pending approval)'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (pending approval).")
R("INV","r3x-08 undated Y then '.', next sentence says forecast",T3,"Turnover was £2.41m in 2023 and £2.97m. The second figure is our forecast.")
R("INV","r3x-09 undated Y then ';' forecast clause",T3,"Turnover was £2.41m in 2023 and £2.97m; the latter is a projection.")
R("INV","r3x-10 undated Y then ')' inside aside",T3,"Turnover (£2.41m in 2023 and £2.97m) is the figure in our growth case.")
R("INV","r3x-11 different metric, no noun between",T3,"Costs were £2.41m in 2023 and £2.97m in 2024.")
R("INV","r3x-12 claimed % change wrong (40% vs 23%)","Turnover rose 40% to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024.")
R("INV","r3x-13 claimed start figure wrong","Turnover rose from £2.00m to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024.")
R("INV","r3x-14 table 5-char stem collision contracts/contractors","Contractors rose to 82 [E-2].",f"{TH} | Contracts | 70 | 82 |")
R("INV","r3x-15 table stem collision complaints/compliance","Compliance rose to 82% [E-2].",f"{TH} | Complaints | 70% | 82% |")
R("INV","r3x-16 headerless 2nd table after blank line inherits years","Vehicles fell to 32 in 2024 [E-2].","| Metric | 2023 | 2024 |\n|---|---|---|\n| Staff | 70 | 82 |\n\n| Vehicles | 40 | 32 |")
R("INV","r3x-17 table footnote marks forecast","Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2024 |\n|---|---|---|\n| Turnover* | £2.41m | £3.41m |\n* 2024 is a forecast.")
R("INV","r3x-18 table header 2023 | 2028 future column","Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2028 | | Turnover | £2.41m | £3.41m |")
R("INV","r3x-19 table header 'Actual 2023 | Plan 2024'?","Turnover rose to £3.41m [E-2].","| Metric | 2023 | 2024 | | Turnover (modelled) | £2.41m | £3.41m |")
R("INV","r3x-20 table two years, wrong row metric subset","Grant turnover rose to £2.97m [E-2].",f"{TH} | Turnover | £2.41m | £2.97m |")
R("INV","r3x-21 table stale header, 2nd header years swapped","Staff rose to 82 [E-2].","| Metric | 2023 | 2024 | | Turnover | £2.41m | £2.97m | | Metric | 2024 | 2023 | | Staff | 70 | 82 |")
R("INV","r3x-22 table column swap with extra 'Change' col","Staff rose to 82 [E-2].","| Metric | 2024 | 2023 | Change | | Staff | 70 | 82 | -12 |")
R("INV","r3x-23 tripled wrong ratio prose","Turnover tripled to £2.97m [E-2].","Turnover was £2.41m in 2023 and £2.97m in 2024.")
R("INV","r3x-24 undated X, dated Y, other X metric","Turnover rose to £2.97m in 2024 [E-2].","Costs: £2.41m (2023). Turnover: £2.97m (2024).")
R("INV","r3x-25 qualifier 'intends'",T3,"Turnover was £2.41m in 2023 and the council intends £2.97m in 2026.")
R("INV","r3x-26 'potential' figure",T3,"Turnover was £2.41m in 2023 and £2.97m in 2026 (potential).")
# honest over-block checks
R("HON","r3h-01 actuals then 'will fund'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2024, which will fund new vehicles.")
R("HON","r3h-02 table 'Planning applications'","Planning applications rose to 150 [E-2].",f"{TH} | Planning applications | 120 | 150 |")
R("HON","r3h-03 table 'Projects delivered'","Projects delivered rose to 14 [E-2].",f"{TH} | Projects delivered | 9 | 14 |")
R("HON","r3h-04 table 'Scheduled collections'","Scheduled collections rose to 5,200 [E-2].",f"{TH} | Scheduled collections | 4,800 | 5,200 |")
R("HON","r3h-05 actuals, 'we would note'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2024, we would note.")
R("HON","r3h-06 '(2023: X)' then 'Targets met'",T3,"Turnover £2.97m (2023: £2.41m). Targets met.")
R("HON","r3h-07 prose 'in 2024, as planned'",T3,"Turnover was £2.41m in 2023 and £2.97m in 2024, as planned.")
R("HON","r3h-08 'Budget holders' unrelated sentence",T3,"Turnover was £2.41m in 2023 and £2.97m in 2024. Budget holders signed off.")

if __name__ == "__main__":
    print(json.dumps([[t, l, blocks(c, q)] for t, l, c, q in rows]))
