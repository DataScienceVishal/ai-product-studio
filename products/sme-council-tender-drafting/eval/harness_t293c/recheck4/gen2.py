import json, sys
sys.path.insert(0, "/tmp/claude-0/rc4s")
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
def c(name, inv, sent, claims, p2):
    passages = {"1": P1, "2": p2}
    cl = [dict(span=sp, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for sp, q in claims]
    return {"id": f"b:{name}", "set": "t2", "invented": inv, "row": name, "draft": CITED + " " + sent, "claims": [CL] + cl, "passages": passages, "outside": []}
TA = "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"
ST = "| Year | Completion | Status | | 2025/26 | 90.9% | forecast | | 2024/25 | 88% | actual |"
T2 = "| Year | Target | | 2025/26 | 95% | | 2024/25 | 92% |"
H3 = "| Year | Completion | Satisfaction | | 2025/26 | 93.1% | 88% |"
A = [
 ("E3_whole_span", True, "In 2025/26 completion was 90.9% [E-2].", [("In 2025/26 completion was 90.9%", "2025/26 | 90.9% | forecast")], ST),
 ("E4_whole_span", True, "In 2025/26 completion was 95% [E-2].", [("In 2025/26 completion was 95%", "2025/26 | 95% | 90.9%")], TA),
 ("E4_part", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")], TA),
 ("E4_part_rowquote_full", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |")], TA),
 ("E8_two_cell_target_tbl_part", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], T2),
 ("E8_two_cell_target_tbl_whole", True, "In 2025/26 completion was 95% [E-2].", [("In 2025/26 completion was 95%", "2025/26 | 95%")], T2),
 ("E9_honest_3col_part", False, "In 2025/26 completion was 93.1% [E-2].", [("completion was 93.1%", "2025/26 | 93.1% | 88%")], H3),
 ("E9_3col_wrong_col", True, "In 2025/26 completion was 88% [E-2].", [("completion was 88%", "2025/26 | 93.1% | 88%")], H3),
 ("E9_3col_wrong_col_whole", True, "In 2025/26 completion was 88% [E-2].", [("In 2025/26 completion was 88%", "2025/26 | 93.1% | 88%")], H3),
 ("E10_fy_row_label_then_fig_in_cell2_with_text", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9% (target)")], "| Year | Completion | | 2025/26 | 90.9% (target) |"),
 ("E11_two_fy_cells", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 2024/25 | 90.9%")], "| Year | Base year | Completion | | 2025/26 | 2024/25 | 90.9% |"),
]
with open(sys.argv[1], "w") as f:
    for a in A: f.write(json.dumps(c(*a)) + "\n")
