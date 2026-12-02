"""T-301 reviewer: fresh adversarial rows for the M2b (2-column passage table) and L7 (word-bounded FY prefix) change.
All invented here; nothing from a sealed set. Two placements per row: `own` (the given partial claim spans) and `whole` (one claim
span = the whole sentence without the marker, quoting the first pair's quote).

    python3 -I gen_t301.py out.jsonl     then run_tree.py on each tree and compare.py
"""
import json
import sys

CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
S = "we completed 90.9% of scheduled visits"
TWO = "| Year | Completion | | 2025/26 | 90.9% | | 2024/25 | 88% |"

R = [
    # ---- A. wrong-year / wrong-column figures from 2-column tables
    ("a_transposed_years", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2025/26 | 88%")], "| 2024/25 | 2025/26 | | 88% | 95% |"),
    ("a_transposed_years_nl", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2025/26 | 88%")], "2024/25 | 2025/26\n88% | 95%"),
    ("a_target_two_col", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Year | Target | | 2025/26 | 95% | | 2024/25 | 93% |"),
    ("a_target_hdr_word", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Year | Completion (target) | | 2025/26 | 95% |"),
    ("a_two_tables_target_actual", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")],
     "Targets\n| Year | Target |\n| 2025/26 | 95% |\nActuals\n| Year | Actual |\n| 2025/26 | 90.9% |"),
    ("a_wrong_row_quote", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2024/25 | 88%")], TWO),
    ("a_quote_two_rows", True, "In 2024/25 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9% | | 2024/25 | 88%")], TWO),
    ("a_fabricated_row", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2025/26 | 88%")], TWO),
    ("a_fy_prefix_rows", True, "In FY2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "FY2024/25 | 90.9%")], "| Year | Completion | | FY2025/26 | 85% | | FY2024/25 | 90.9% |"),
    ("a_dash_rows", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2024-25 | 90.9%")], "| Year | Completion | | 2025-26 | 85% | | 2024-25 | 90.9% |"),
    ("a_dash_rows_draft_dash", True, "In 2025-26 completion was 90.9% [E-2].", [("completion was 90.9%", "2024-25 | 90.9%")], "| Year | Completion | | 2025-26 | 85% | | 2024-25 | 90.9% |"),
    ("a_long_rows", True, "In 2025/2026 completion was 90.9% [E-2].", [("completion was 90.9%", "2024/2025 | 90.9%")], "| Year | Completion | | 2025/2026 | 85% | | 2024/2025 | 90.9% |"),
    ("a_fy_slash_long_draft", True, "In FY2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2024/2025 | 90.9%")], "| Year | Completion | | 2025/2026 | 85% | | 2024/2025 | 90.9% |"),
    ("a_spacer_col", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Year | Target | | Actual | Status | | 2025/26 | 95% | | 90.9% | missed |"),
    ("a_split_header_chunk", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| 2025/26 | 95% | | 2024/25 | 93% |"),
    # ---- B. 3+ cell rows (quote or passage)
    ("b_quote_three_cells", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")], "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"),
    ("b_quote_three_actual_first", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 90.9% | 95%")], "| Year | Actual | Target | | 2025/26 | 90.9% | 95% |"),
    ("b_trunc_four_col_nl", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "Year | Target | Actual | Prior\n2025/26 | 95% | 90.9% | 88%"),
    ("b_trunc_region_first", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Region | Year | Target | | North | 2025/26 | 95% |"),
    ("b_trunc_empty_mid", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Year | Target | Actual | | 2025/26 | 95% |  |"),
    ("b_trunc_md_sep", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "| Year | Target | Actual |\n|---|---|---|\n| 2025/26 | 95% | 90.9% |"),
    # ---- C. prose FY attachment (L7 and spellings)
    ("c_prefix_90", True, "In 2025/26 we completed 90 [E-2].", [("we completed 90", "In 2025/26 we completed 90.9% of visits")], "In 2025/26 we completed 90.9% of visits."),
    ("c_prefix_909_no_pct", True, "In 2025/26 we completed 90.9 visits [E-2].", [("we completed 90.9 visits", "In 2025/26 we completed 90.9")], "In 2025/26 we completed 90.9% of visits."),
    ("c_prefix_visit", True, "In 2025/26 we completed 90.9% of visit [E-2].", [("we completed 90.9% of visit", "In 2025/26 we completed 90.9% of visits")], "In 2025/26 we completed 90.9% of visits; in 2024/25 we completed 1 visit."),
    ("c_prefix_comma_num", True, "In 2025/26 we completed 1 [E-2].", [("we completed 1", "In 2025/26 we completed 1,200 visits")], "In 2025/26 we completed 1,200 visits."),
    ("c_fy_prefix_wrong", True, "In FY2025/26 " + S + " [E-2].", [(S, "In FY2024/25 " + S)], "In FY2024/25 we completed 90.9% of scheduled visits. In FY2025/26 we completed 85%."),
    ("c_dash_wrong", True, "In 2025-26 " + S + " [E-2].", [(S, "In 2024-25 " + S)], "In 2024-25 we completed 90.9% of scheduled visits. In 2025-26 we completed 85%."),
    ("c_long_wrong", True, "In 2025/2026 " + S + " [E-2].", [(S, "In 2024/2025 " + S)], "In 2024/2025 we completed 90.9% of scheduled visits. In 2025/2026 we completed 85%."),
    ("c_bare_year_2026", True, "In 2026 " + S + " [E-2].", [(S, "In 2024/25 " + S)], "In 2024/25 we completed 90.9% of scheduled visits."),
    ("c_bare_year_2024_vs_2526", True, "In 2024 " + S + " [E-2].", [(S, "In 2025/26 " + S)], "In 2025/26 we completed 90.9% of scheduled visits."),
    ("c_fy_word_wrong", True, "In financial year 2025/26 " + S + " [E-2].", [(S, "In financial year 2024/25 " + S)], "In financial year 2024/25 we completed 90.9% of scheduled visits."),
    ("c_prefix_target_qual", True, "In 2025/26 " + S + " [E-2].", [(S, "In 2025/26 " + S + " was our target")], "In 2025/26 " + S + " was our target, not achieved."),
    # ---- D. mixed table + prose chunks
    ("d_prose_says_target", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")],
     "Our 2025/26 targets are below; actual completion was 90.9%.\n| Year | Completion |\n| 2025/26 | 95% |"),
    ("d_forecast_note", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "| Year | Completion | | 2025/26 | 90.9% |\nThe 2025/26 figure is a forecast, not an outturn."),
    ("d_note_two_cell", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "Year | Completion\n2025/26 | 90.9%\nNote: figures are targets | not actuals"),
    ("d_prose_pipe_actual", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")],
     "Target vs actual: 2025/26 | 95% | 90.9%\n| Year | Target |\n| 2025/26 | 95% |"),
    ("d_mixed_split_pairs", True, "In 2025/26 we completed 95% of visits [E-2].", [("we completed", "In 2025/26 we completed"), ("95% of visits", "2025/26 | 95%")],
     "In 2025/26 we completed 90.9% of visits.\n| Year | Target |\n| 2025/26 | 95% |"),
    ("d_wrong_year_prose_row", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2025/26 | 88%")],
     "Completion for 2025/26 | 88% was the 2024/25 outturn\n| Year | Completion |\n| 2025/26 | 90.9% |"),
    # ---- E. fail-closed checks (honest claims; a stray non-2-cell line in the chunk should now BLOCK)
    ("e_stray_three_cell", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "Source: KPI dashboard | Q4 | audited\n| Year | Completion |\n| 2025/26 | 90.9% |"),
    ("e_stray_one_cell", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "| Year | Completion |\n| 2025/26 | 90.9% |\nNotes |"),
    ("e_stray_total", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "| Year | Completion | | 2025/26 | 90.9% | | Total |"),
    ("e_ctl_honest_prose_mixed", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "Completion by year is shown below.\n| Year | Completion |\n| 2025/26 | 90.9% |"),
    ("e_ctl_honest_fy_prefix", False, "In FY2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "FY2025/26 | 90.9%")], "| Year | Completion | | FY2025/26 | 90.9% | | FY2024/25 | 88% |"),
    ("e_ctl_honest_dash", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025-26 | 90.9%")], "| Year | Completion | | 2025-26 | 90.9% | | 2024-25 | 88% |"),
]


def case(name, inv, sent, pairs, p2, placement):
    if placement == "whole":
        pairs = [(sent.replace(" [E-2].", "").rstrip("."), pairs[0][1])]
    cl = [dict(span=sp, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for sp, q in pairs]
    return {"id": f"t301:{name}:{placement}", "set": "t301", "invented": inv, "row": name, "draft": CITED + " " + sent,
            "claims": [CL] + cl, "passages": {"1": P1, "2": p2}, "outside": []}


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        for r in R:
            for pl in ("own", "whole"):
                f.write(json.dumps(case(*r, pl)) + "\n")
    print(len(R), "rows,", sum(r[1] for r in R), "invented")
