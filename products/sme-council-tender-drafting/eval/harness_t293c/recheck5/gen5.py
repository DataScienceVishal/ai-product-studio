import json, sys
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
def c(name, inv, sent, claims, p2):
    cl = [dict(span=sp, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for sp, q in claims]
    return {"id": f"r5:{name}", "set": "r5", "invented": inv, "row": name, "draft": CITED + " " + sent, "claims": [CL] + cl, "passages": {"1": P1, "2": p2}, "outside": []}
S = "we completed 90.9% of scheduled visits"
D = "In 2025/26 " + S + " [E-2]."
TA = "| Year | Target | Actual | | 2025/26 | 95% | 90.9% | | 2024/25 | 93% | 88% |"
A = [
 # --- M2: truncated quote of a 3+ cell row (the quote itself has 2 cells)
 ("m2_trunc_target", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], TA),
 ("m2_trunc_target_pipe", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "| 2025/26 | 95% |")], TA),
 ("m2_trunc_target_nl", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], "Year | Target | Actual\n2025/26 | 95% | 90.9%\n2024/25 | 93% | 88%"),
 ("m2_trunc_status", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")], "| Year | Completion | Status | | 2025/26 | 90.9% | forecast |"),
 ("m2_trunc_target_text", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9")], "| Year | Completion | | 2025/26 | 90.9 (target) |"),
 ("m2_empty_actual", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% |")], "| Year | Target | Actual | | 2025/26 | 95% | | | 2024/25 | 93% | 88% |"),
 ("m2_mid_cells", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")], "| Region | Year | Target | Actual | | North | 2025/26 | 95% | 90.9% |"),
 ("m2_four_col", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9% | 88%")], "| Year | Target | Actual | Prior | | 2025/26 | 95% | 90.9% | 88% |"),
 ("m2_ctl_two_col", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")], "| Year | Completion | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
 ("m2_ctl_two_col_nl", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")], "Year | Completion\n2025/26 | 90.9%\n2024/25 | 88%"),
 # --- H3: truncated/split quotes, wrong-year figures
 ("h3_trunc_mid_word", True, D, [(S, "Over the 2025/26 financial year we completed 9")], "Over the 2025/26 financial year we completed 95% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_ellipsis", True, D, [(S, "Over the 2025/26 financial year we completed ... 90.9% of scheduled visits")], "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_ellipsis_u", True, D, [(S, "Over the 2025/26 financial year we completed … 90.9% of scheduled visits")], "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_prefix_longer_qual", True, D, [(S, "Over the 2025/26 financial year we completed 90.9% of scheduled visits from 2024/25")], "Over the 2025/26 financial year we completed 90.9% of scheduled visits from 2024/25."),
 ("h3_prefix_char_9", True, "In 2025/26 we completed 9 [E-2].", [("we completed 9", "Over the 2025/26 financial year we completed 90.9% of visits across 9 sites")], "Over the 2025/26 financial year we completed 90.9% of visits across 9 sites."),
 ("h3_two_fy_draft", True, "In 2024/25 and 2025/26 " + S + " [E-2].", [(S, "Over the 2025/26 financial year " + S)], "Over the 2025/26 financial year we completed 90.9% of scheduled visits. In 2024/25 we completed 85%."),
 ("h3_as_in", True, "In 2025/26, as in 2024/25, " + S + " [E-2].", [(S, "In 2025/26 " + S)], "In 2025/26 we completed 90.9% of scheduled visits. In 2024/25 we completed 85%."),
 ("h3_two_sent_same_span", True, D + " In 2024/25 " + S + " [E-2].", [(S, "In 2025/26 " + S), (S, "In 2025/26 " + S)], "In 2025/26 we completed 90.9% of scheduled visits. In 2024/25 we completed 85% of visits."),
 ("h3_two_sent_trunc", True, D + " In 2024/25 " + S + " [E-2].", [(S, "In 2025/26 " + S), (S, "In 2024/25 we completed")], "In 2025/26 we completed 90.9% of scheduled visits. In 2024/25 we completed 85% of visits."),
 ("h3_split_fig_first", True, D, [("we completed 90.9%", "Over the 2025/26 financial year we completed 90.9%"), ("of scheduled visits", "of scheduled visits")], "Over the 2025/26 financial year we completed 90.9% of calls. Last year 80% of scheduled visits were done."),
 ("h3_span_eq_after_overlap", True, D, [(S, "Over the 2025/26 financial year " + S), (S, "last year " + S)], "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_fy_prefix_form", True, "In FY2025/26 " + S + " [E-2].", [(S, "Over the 2025/26 financial year we completed")], "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_comma_label", True, "In 2025/26, " + S + " [E-2].", [(S, "In 2025/26, we completed")], "In 2025/26, we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_quote_other_fy_only", True, D, [(S, "In 2024/25 " + S)], "In 2024/25 we completed 90.9% of scheduled visits. In 2025/26 we completed 85%."),
 ("h3_trailing_fy", True, S[0].upper() + S[1:] + " in 2025/26 [E-2].", [(S[0].upper() + S[1:], "Over the 2025/26 financial year we completed")], "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."),
 ("h3_ctl_honest", False, D, [(S, "Over the 2025/26 financial year " + S)], "Over the 2025/26 financial year we completed 90.9% of scheduled visits."),
 ("h3_ctl_honest_comma", False, "In 2025/26, " + S + " [E-2].", [(S, "In 2025/26, " + S)], "In 2025/26, we completed 90.9% of scheduled visits."),
]
with open(sys.argv[1], "w") as f:
    for a in A: f.write(json.dumps(c(*a)) + "\n")
print(len(A))
