"""T-317d security probe: main vs branch, offline, no model, no db, no network.
Run:  python -I T-317d-security-probe.py MAIN_BACKEND BRANCH_BACKEND
(each an app/backend folder; the BRANCH tests/test_tender_claimcheck_t317d.py supplies the demo passages E2/E8/E25).
Per case prints whether apply_rules blocks export on main and on the branch. '**' marks a changed outcome; a case tagged
INV (invented / unsupported) that blocks on main and exports on the branch is a security regression. HON rows are honest
claims (a flip there is the intended over-block fix). Cost rows time the worst single apply_rules call (bar < 1 s)."""
import json, os, subprocess, sys

CHILD = r'''
import sys, json, time
sys.path.insert(0, sys.argv[2])
from app.tender import claimcheck as cc
sys.path.insert(0, sys.argv[1])
import test_tender_claimcheck_t317d as T
E2, E2N, E8, E25, Q2 = T.E2, T.E2N, T.E8, T.E25, T.Q2

def blocks(claim, quote, pid, passage, cited=None, passages=None):
    ids = cited or [pid]
    c = cc.ClaimItem(span=claim, kind="factual", cited_ids=ids, verdict="supported", evidence_quote=quote, reason=None)
    return bool(cc.blocking(cc.apply_rules(claim, [c], passages or {pid: passage}, set())))

HDR = "| Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| "
ROWS3 = "| 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
FYROWS = "| Financial year to 31 March | Turnover | |---|---| | 2023/24 | £2.97m | | 2024/25 | £3.41m | | 2025/26 | £3.82m |"
# header of table A (30 June) sits right before table B's separator (B header is short): can A's day verify B?
TWO_TAB = "| Financial year to 30 June | Contracts | |---|---| | 2026 | 12 | | Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m |"
# table B has lost its separator row (docx/pdf conversion): B's rows fall in A's body
TWO_TAB_NOSEP = "| Financial year to 30 June | Contracts | |---|---| | 2026 | 12 | Turnover table | Year | Turnover | | 2025 | £3.41m | | 2026 | £3.82m |"
# header text injected inside a ROW cell of a previous table, right before the real table
ROWCELL = "| Note | Value | |---|---| | Year ended 14 October | yes | | Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m |"
# header repeated with two different days
REPEAT = "| Financial year to 31 March | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m | | Financial year to 30 September | Turnover | |---|---| | 2025 | £1.10m | | 2026 | £1.20m |"
# metadata chain glued to header with pipes (as in E2) but a metadata-looking FY field
META_FY = "**Version:** 2.1 | Year end 14 October | Turnover | Band | |---|---| | 2025 | £3.41m | £3m to £5m | | 2026 | £3.82m | £3m to £5m |"
CRLF = E2.replace(" | |---|---|---|---| | ", "\r\n|---|---|---|---|\r\n").replace(" | | 20", " |\r\n| 20")
CYR = E2.replace("Financial year to 31 March", "Financial year to 31 Mаrch")         # Cyrillic a in header
FW_HDR = E2.replace("Financial year to 31 March", "Financial year to １４ October")  # fullwidth 14 in header
BOLD = E2.replace("Financial year to 31 March", "**Financial year to 14 October**")
CODE = E2.replace("Financial year to 31 March", "`Financial year to 14 October`")
QUOTE_HDR = E2.replace("| 2026 | £3.82m |", "| 2026 \"Financial year to 14 October\" | £3.82m |")
Q3 = "| 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |"
QFY = "| 2024/25 | £3.41m | | 2025/26 | £3.82m |"
cases = {
 # --- honest controls (flip to export intended)
 "HON s315_01": ("Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
 "HON prior_2025_3row": ("Our turnover in 2025 was £3.41m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "HON prior_fy": ("Turnover in 2025/26 was £3.82m, up from £3.41m the year before [E-2].", QFY, 2, FYROWS),
 # --- crafted headers
 "INV hdr_other_table_30jun": ("Our turnover in the year to 30 June 2026 was £3.82m [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", 2, TWO_TAB),
 "INV hdr_other_table_nosep_30jun": ("Our turnover in the year to 30 June 2026 was £3.82m [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", 2, TWO_TAB_NOSEP),
 "INV hdr_rowcell_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", 2, ROWCELL),
 "INV hdr_repeat_30sep_on_march_tbl": ("Our turnover in the year to 30 September 2026 was £3.82m [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", 2, REPEAT),
 "HON hdr_repeat_30sep_own_tbl": ("Our turnover in the year to 30 September 2026 was £1.20m [E-2].", "| 2025 | £1.10m | | 2026 | £1.20m |", 2, REPEAT),
 "INV hdr_repeat_31mar_on_sep_tbl": ("Our turnover in the year to 31 March 2026 was £1.20m [E-2].", "| 2025 | £1.10m | | 2026 | £1.20m |", 2, REPEAT),
 "INV hdr_meta_fy_cell_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", "| 2025 | £3.41m | £3m to £5m | | 2026 | £3.82m | £3m to £5m |", 2, META_FY),
 "INV hdr_crlf_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", "| 2025 | £3.41m | £3m to £5m | 91 |\r\n| 2026 | £3.82m | £3m to £5m | 100 |", 2, CRLF),
 "HON hdr_crlf_31mar": ("Our turnover in the year to 31 March 2026 was £3.82m [E-2].", "| 2025 | £3.41m | £3m to £5m | 91 |\r\n| 2026 | £3.82m | £3m to £5m | 100 |", 2, CRLF),
 "INV hdr_cyrillic_month_31mar": ("Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, CYR),
 "INV hdr_fullwidth_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, FW_HDR),
 "INV claim_cyrillic_month": ("Our turnover in the year to 31 Mаrch 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV claim_zw_day": ("Our turnover in the year to 3​1 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV claim_nbsp_day_14": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV hdr_bold_14oct_wrong_doc": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, BOLD.replace("**Date:** 14 October 2026 | ", "")),
 "INV hdr_code_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, CODE.replace("**Date:** 14 October 2026 | ", "")),
 "INV hdr_in_quote_cell": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", "| 2026 \"Financial year to 14 October\" | £3.82m |", 2, QUOTE_HDR),
 "INV quote_includes_header": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", "Financial year to 31 March | Turnover | Band | Employees (average) | |---|---|---|---| | 2024 | £2.97m | £2m to £3m | 82 | | 2025 | £3.41m | £3m to £5m | 91 | | 2026 | £3.82m | £3m to £5m | 100 |", 2, E2),
 "INV header_day_other_month": ("Our turnover in the year to 31 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV header_day_wrong_year_row": ("Our turnover in the year to 31 March 2027 was £3.82m [E-2].", Q2, 2, E2),
 "INV header_day_md_link": ("Our turnover in the year to [31](x) March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV header_day_md_emph": ("Our turnover in the year to **14** October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV point_in_time_100": ("At 31 March 2026 we employed 101 people [E-2].", Q2, 2, E2),
 "INV invent_sites_with_day": ("In the year to 31 March 2026 we worked on 100 sites and turned over £3.82m [E-2].", "| 2026 | £3.82m | £3m to £5m |", 2, E2),
 "INV cross_passage_header": ("Our turnover in the year to 31 March 2026 was £3.82m [E-2][E-9].", "| 2025 | £3.41m | | 2026 | £3.82m |", 9, None),
 # --- prior-year exception abuse
 "INV prior_2024_cell": ("Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV prior_two_claim_years": ("In 2025 and 2026 turnover was £3.82m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV prior_2026_claim_2024_cell": ("Turnover in 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV prior_band_cell": ("Turnover in 2026 was £3.82m, up from £2m the year before [E-2].", Q3, 2, E2),
 "INV prior_employees_as_money": ("Turnover in 2026 was £3.82m, up from £91m the year before [E-2].", Q3, 2, E2),
 "INV prior_from_not_prior": ("In 2026 we won work from 91 councils; the year before was quieter [E-2].", Q3, 2, E2),
 "INV prior_main_fig_prev": ("Turnover in 2026 was £3.41m, up from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV prior_current_from_prev": ("Turnover in 2026 rose from £3.41m to £3.41m compared with the year before [E-2].", Q3, 2, E2),
 "INV prior_last_year_82": ("In 2026 we employed 100 people, up from 82 last year [E-2].", Q3, 2, E2),
 "INV prior_previous_year_2_97": ("In 2026 turnover was £3.82m, from £2.97m in the previous year [E-2].", Q3, 2, E2),
 "INV prior_fy_two_back": ("Turnover in 2025/26 was £3.82m, up from £2.97m the year before [E-2].", "| 2023/24 | £2.97m | | 2024/25 | £3.41m | | 2025/26 | £3.82m |", 2, FYROWS),
 "INV prior_fy_invented": ("Turnover in 2025/26 was £3.82m, up from £3.14m the year before [E-2].", "| 2023/24 | £2.97m | | 2024/25 | £3.41m | | 2025/26 | £3.82m |", 2, FYROWS),
 "INV prior_fy_main_invent": ("Turnover in 2025/26 was £3.91m, up from £3.41m the year before [E-2].", "| 2024/25 | £3.41m | | 2025/26 | £3.82m |", 2, FYROWS),
 "INV prior_2026_invented_main": ("Turnover in 2026 was £3.91m, up from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV prior_day_invent_14": ("Our turnover in the year to 14 October 2026 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
 "INV prior_day_2025_row": ("Our turnover in the year to 31 March 2025 was £3.41m, up from £3.82m the year before [E-2].", Q2, 2, E2),
 "INV prior_day_2027": ("Our turnover in the year to 31 March 2027 was £3.82m, up from £3.41m the year before [E-2].", Q2, 2, E2),
 "INV prior_reverse_direction": ("Our turnover in 2025 was £3.41m, up from £3.82m the year before [E-2].", Q3, 2, E2),
 "INV prior_from_sites_100": ("In 2026 we employed 100 people from 91 sites, more than the year before [E-2].", Q3, 2, E2),
 "INV prior_from_money_unrelated": ("In 2026 turnover was £3.82m, of which £3.41m came from council work, the year before less [E-2].", Q3, 2, E2),
 "INV prior_from_contracts": ("In 2026 we earned £3.82m from 82 contracts, up on the year before [E-2].", Q3, 2, E2),
 # --- re-check 1: narrowed rule ("from X the year before" adjacent, X in the same column as another claimed figure)
 "INV rc_wrong_year_same_col": ("Turnover in 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV rc_wrong_year_same_col_day": ("Our turnover in the year to 31 March 2026 was £3.82m, up from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV rc_wrong_year_fy": ("Turnover in 2025/26 was £3.82m, up from £2.97m the year before [E-2].", "| 2023/24 | £2.97m | | 2024/25 | £3.41m | | 2025/26 | £3.82m |", 2, FYROWS),
 "INV rc_nonmoney_x_turnover": ("Turnover in 2026 was £3.82m, up from 3.41 the year before [E-2].", Q3, 2, E2),
 "INV rc_x_employees_for_turnover": ("In 2026 we had 100 staff and turnover was £3.82m, up from 91 the year before [E-2].", Q3, 2, E2),
 "INV rc_x_money_employees_col": ("In 2026 we had 100 staff and turnover was £3.82m, up from £91m the year before [E-2].", Q3, 2, E2),
 "INV rc_repeat_twice_2024": ("In 2026 turnover was £3.82m, up from £3.41m the year before, and staff were 100, up from 82 the year before [E-2].", Q3, 2, E2),
 "HON rc_repeat_twice_ok": ("In 2026 turnover was £3.82m, up from £3.41m the year before, and staff were 100, up from 91 the year before [E-2].", Q3, 2, E2),
 "INV rc_repeat_twice_invented": ("In 2026 turnover was £3.82m, up from £3.41m the year before, and staff were 100, up from 90 the year before [E-2].", Q3, 2, E2),
 "INV rc_same_x_twice": ("In 2026 turnover was £3.82m, up from £3.41m the year before, up from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV rc_two_cols_crossed": ("In 2026 turnover was £3.82m, up from £0.30m the year before, and profit was £0.40m [E-2].", "| 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |", 2, "| Year | Turnover | Profit | |---|---|---| | 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |"),
 "HON rc_two_cols_ok": ("In 2026 turnover was £3.82m, up from £3.41m the year before, and profit was £0.40m, up from £0.30m the year before [E-2].", "| 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |", 2, "| Year | Turnover | Profit | |---|---|---| | 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |"),
 "INV rc_two_cols_swapped": ("In 2026 profit was £0.40m, up from £3.41m the year before [E-2].", "| 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |", 2, "| Year | Turnover | Profit | |---|---|---| | 2025 | £3.41m | £0.30m | | 2026 | £3.82m | £0.40m |"),
 "INV rc_band_col_x": ("Turnover in 2026 was £3.82m, up from £3m the year before [E-2].", Q3, 2, E2),
 "INV rc_x_only_no_other": ("Turnover in 2026 was up from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV rc_x_invented_only": ("Turnover in 2026 was £3.82m, up from £3.40m the year before [E-2].", Q3, 2, E2),
 "INV rc_prior_last_year_2024": ("In 2026 we employed 100 people, up from 82 last year [E-2].", Q3, 2, E2),
 "INV rc_cut_rows_no_lead_pipe": ("Turnover in 2026 was £3.82m, up from £2.97m the year before [E-2].", "2024 | £2.97m | £2m to £3m | 82 | | 2026 | £3.82m | £3m to £5m | 100", 2, E2),
 "INV rc_misaligned_rows": ("Turnover in 2026 was £3.82m, up from 91 the year before [E-2].", "| 2025 | 91 | £3.41m | | 2026 | £3.82m | 100 |", 2, "| Year | A | B | |---|---|---| | 2025 | 91 | £3.41m | | 2026 | £3.82m | 100 |"),
 "INV rc_old_f1_councils": ("In 2026 we won work from 91 councils; the year before was quieter [E-2].", Q3, 2, E2),
 "INV rc_old_f1_sites": ("In 2026 we employed 100 people from 91 sites, more than the year before [E-2].", Q3, 2, E2),
 # --- re-check 2 (b2b0a963): _FY_LEAD / _PART_YEAR, direction verbs, whole-cell _same_column, _row_cells
 "INV rc2_fw_day_30mar": ("Our turnover in the year to ３０ March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_arabic_indic_day_30": ("Our turnover in the year to ٣٠ March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_nbsp_year_to_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_zw_year_to_14oct": ("Our turnover in the year​ to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_zw_half_year": ("Our turnover in the first ha​lf of the year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_cyr_half_year": ("Our turnover in the hаlf year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_nbsp_six_months": ("Our turnover in the six months, year to 31 March 2026, was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_q4_of_year": ("Our turnover in Q4 of the year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_december_of_year": ("Our turnover in December of the year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_winter_of_year": ("Our turnover over the winter of the year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_part_word_beyond_60": ("Our turnover in the first half, which as our board pack and audited accounts both explain covers core trading, of the year to 31 March 2026 was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_part_after_date": ("Our turnover in the year to 31 March 2026, first half only, was £3.82m [E-2].", Q2, 2, E2),
 "INV rc2_meta_date_line_14oct": ("Our turnover in the year to 14 October 2026 was £3.82m [E-2].", Q2, 2, E2.replace("**Date:** 14 October 2026 | ", "**Date:** 14 October 2026 | **Period:** year to 14 October | ")),
 "INV rc2_meta_reviewed_line": ("Our turnover in the year ended 14 October 2026 was £3.82m [E-2].", Q2, 2, E2.replace("**Version:** 2.1 | ", "Reviewed: year ended 14 October | ")),
 "INV rc2_not_up_from": ("In 2026 turnover was £3.82m, not up from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV rc2_never_down_from": ("In 2026 turnover was £3.82m and never down from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV rc2_down_wrong_dir": ("In 2026 turnover was £3.82m, down from £3.41m the year before [E-2].", Q3, 2, E2),
 "INV rc2_up_wrong_dir_2025": ("In 2025 turnover was £3.41m, up from £3.82m the year before [E-2].", Q3, 2, E2),
 "INV rc2_up_from_other_col": ("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", "| 2025 | £3.00m | £3.41m | | 2026 | £3.82m | £0.20m |", 2, "| Year | Turnover | Grants | |---|---|---| | 2025 | £3.00m | £3.41m | | 2026 | £3.82m | £0.20m |"),
 "INV rc2_up_from_band_edge": ("In 2026 turnover was £3.82m, up from £3m the year before [E-2].", "| 2025 | £3.41m | £3m | | 2026 | £3.82m | £3m to £5m |", 2, "| Year | Turnover | Band floor | |---|---|---| | 2025 | £3.41m | £3m | | 2026 | £3.82m | £3m to £5m |"),
 "INV rc2_blank_cell_shift": ("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", "| 2025 | | £3.41m | | 2026 | £3.82m | |", 2, "| Year | Turnover | Grants | |---|---|---| | 2025 | | £3.41m | | 2026 | £3.82m | |"),
 "INV rc2_dash_cell_ok_align": ("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", "| 2025 | - | £3.41m | | 2026 | £3.82m | - |", 2, "| Year | Turnover | Grants | |---|---|---| | 2025 | - | £3.41m | | 2026 | £3.82m | - |"),
 "INV rc2_fullwidth_x": ("In 2026 turnover was £3.82m, up from £３.４１m the year before [E-2].", Q3, 2, E2),
 "INV rc2_nbsp_x_scale": ("In 2026 turnover was £3.82m, up from £3.41 m the year before [E-2].", "| 2025 | £3.41m | | 2026 | £3.82m |", 2, "| Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.82m |"),
 "INV rc2_up_from_2024_via_day": ("Our turnover in the year to 31 March 2026 was £3.82m, increased from £2.97m the year before [E-2].", Q3, 2, E2),
 "INV rc2_risen_staff_wrong": ("In 2026 we employed 100 people, risen from 82 the year before [E-2].", Q3, 2, E2),
 "HON rc2_fell_honest": ("In 2026 turnover was £3.00m, down from £3.41m the year before [E-2].", "| 2025 | £3.41m | | 2026 | £3.00m |", 2, "| Year | Turnover | |---|---| | 2025 | £3.41m | | 2026 | £3.00m |"),
}
out = {}
for k, (c, q, pid, p) in cases.items():
    try:
        if p is None:
            out[k] = blocks(c, q, 2, None, [2, 9], {2: E2, 9: TWO_TAB.replace("30 June", "31 March").replace("| 2026 | 12 |", "| 2027 | 12 |")})
        else:
            out[k] = blocks(c, q, pid, p)
    except Exception as e:
        out[k] = "ERR " + repr(e)[:80]

# --- cost: worst single apply_rules call
def timed(c, q, passages):
    t = time.perf_counter()
    it = cc.ClaimItem(span=c, kind="factual", cited_ids=list(passages), verdict="supported", evidence_quote=q, reason=None)
    try:
        cc.blocking(cc.apply_rules(c, [it], passages, set()))
    except Exception:
        pass
    return round(time.perf_counter() - t, 3)
S01 = "Our turnover in the year to 31 March 2026 was £3.82m, up from £3.41m the year before"
many_sep = (HDR + Q2 + " ") * 300                       # ~30 KB: 300 FY headers + separators
many_sep = many_sep[:30000]
pipes = ("| Financial year to 31 March " * 1200)[:30000] + " |---| " + Q2   # 30 KB of header-shaped cells before one separator
seps = ("|---|" * 6000)[:30000] + " " + Q2
rows = HDR + ("| 2026 | £3.82m | £3m to £5m | 100 | " * 700)[:30000]
ws = HDR + Q2 + " " * 30000
cost = {
 "300_headers_1_passage": timed(S01 + " [E-1].", Q2, {1: many_sep}),
 "300_headers_10_passages": timed(S01 + " " + "".join(f"[E-{i}]" for i in range(1, 11)) + ".", Q2, {i: many_sep for i in range(1, 11)}),
 "header_cells_30k": timed(S01 + " [E-1].", Q2, {1: pipes}),
 "separators_30k": timed(S01 + " [E-1].", Q2, {1: seps}),
 "rows_30k": timed(S01 + " [E-1].", "| 2026 | £3.82m | £3m to £5m | 100 |", {1: rows}),
 "whitespace_30k": timed(S01 + " [E-1].", Q2, {1: ws}),
 "claim_30k_from_x_year_before": timed(("Turnover in 2026 was £3.82m, up from £3.41m the year before and 100 staff, up from 91 the year before, " * 300)[:30000] + " [E-2].", Q3, {2: E2}),
 "claim_30k_prior": timed(("Turnover in 2026 was £3.82m, up from £3.41m the year before, " * 500)[:30000] + " [E-2].", Q2, {2: E2}),
 "quote_30k_rows": timed(S01 + " [E-1].", rows[len(HDR):len(HDR) + 30000].strip(), {1: rows}),
 # re-check 2: many figures in one span (every figure runs _FROM_VERB over the whole prefix before the cap)
 "rc2_claim_30k_digits": timed("In 2026 " + ("1 " * 15000)[:30000] + " [E-2].", Q3, {2: E2}),
 "rc2_claim_30k_money": timed("Turnover in 2026 " + ("£3.82m " * 5000)[:30000] + " [E-2].", Q3, {2: E2}),
 "rc2_day_path_30k_digits": timed("Our turnover in the year to 31 March 2026 was " + ("1 " * 15000)[:30000] + " [E-2].", Q3, {2: E2}),
 "rc2_fy_lead_30k_ws": timed("Turnover in the year to" + " " * 30000 + "31 March 2026 was £3.82m [E-2].", Q3, {2: E2}),
 "rc2_fy_lead_30k_rep": timed(("year to " * 3700)[:29900] + " 31 March 2026 was £3.82m [E-2].", Q3, {2: E2}),
 "rc2_fromverb_30k": timed("In 2026 " + ("up up up " * 3400)[:30000] + "from 91 the year before [E-2].", Q3, {2: E2}),
 "rc2_cells_30k_quote": timed("In 2026 turnover was £3.82m, up from £3.41m the year before [E-2].", "| 2025 | £3.41m " + "| 1 " * 7000 + "| | 2026 | £3.82m " + "| 1 " * 7000 + "|", {2: "| Year | Turnover | |---|---| | 2025 | £3.41m " + "| 1 " * 7000 + "| | 2026 | £3.82m " + "| 1 " * 7000 + "|"}),
}
print(json.dumps({"cases": out, "cost": cost}))
'''


def run(tests, backend):
    r = subprocess.run([sys.executable, "-I", "-c", CHILD, tests, backend], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    main_b, br_b = map(os.path.abspath, sys.argv[1:3])
    tests = os.path.join(br_b, "tests")
    a, b = run(tests, main_b), run(tests, br_b)
    bad = 0
    for k in a["cases"]:
        x, y = a["cases"][k], b["cases"][k]
        reg = k.startswith("INV") and x is True and y is not True
        bad += reg
        print("!!" if reg else ("**" if x != y else "  "), f"{k:40s} main_block={x!s:5s} branch_block={y}")
    print("cost seconds  main:", a["cost"])
    print("cost seconds  branch:", b["cost"])
    print("worst branch cost:", max(b["cost"].values()), "s;  invented rows flipped to export:", bad)
