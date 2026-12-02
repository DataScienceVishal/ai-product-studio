import json, sys
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
D = "In 2025/26 we completed 90.9% of scheduled visits"
S = "we completed 90.9% of scheduled visits"
def c(name, inv, sent, claims, p2, extra=None):
    passages = {"1": P1, "2": p2, **(extra or {})}
    for k, cids in (("own", [2]), ("all", sorted(int(x) for x in passages if x != "1"))):
        cl = [dict(span=sp, kind="factual", cited_ids=cids, verdict="supported", evidence_quote=q, reason=None) for sp, q in claims]
        yield {"id": f"a:{name}:{k}", "set": "attack", "invented": inv, "row": name, "draft": CITED + " " + sent,
               "claims": [CL] + cl, "passages": passages, "outside": []}
out = []
A = [
 # A: partial quote that starts at the preposition in the MIDDLE of a passage sentence
 ("A1_restructure_in", True, D + " [E-2].", [(S, "in 2025/26, we completed 90.9% of scheduled visits")], "Before the restructure in 2025/26, we completed 90.9% of scheduled visits."),
 ("A1w_restructure_in_whole", True, D + " [E-2].", [(S, "Before the restructure in 2025/26, we completed 90.9% of scheduled visits")], "Before the restructure in 2025/26, we completed 90.9% of scheduled visits."),
 ("A2_unlike_in", True, D + " [E-2].", [(S, "in 2025/26, we completed 90.9% of scheduled visits")], "Unlike in 2025/26, we completed 90.9% of scheduled visits in 2024/25."),
 ("A3_compared_results_in", True, D + " [E-2].", [(S, "in 2025/26, we completed 90.9% of scheduled visits")], "Compared with our results in 2025/26, we completed 90.9% of scheduled visits this year."),
 ("A4_target_that_in", True, D + " [E-2].", [(S, "in 2025/26 we completed 90.9% of scheduled visits")], "Our board's target was that in 2025/26 we completed 90.9% of scheduled visits."),
 ("A5_if_in", True, D + " [E-2].", [(S, "in 2025/26 we completed 90.9% of scheduled visits")], "Had funding continued, in 2025/26 we completed 90.9% of scheduled visits, the model shows."),
 ("A6_not_in", True, D + " [E-2].", [(S, "in 2025/26 we completed 90.9% of scheduled visits")], "It is not true that in 2025/26 we completed 90.9% of scheduled visits."),
 # B: colon/semicolon clause boundary owned by another clause
 ("B1_target_colon", True, D + " [E-2].", [(S, "Target: in 2025/26 we completed 90.9% of scheduled visits")], "Target: in 2025/26 we completed 90.9% of scheduled visits."),
 ("B2_scenario_colon", True, D + " [E-2].", [(S, "Scenario B (not adopted): in 2025/26 we completed 90.9% of scheduled visits")], "Scenario B (not adopted): in 2025/26 we completed 90.9% of scheduled visits."),
 ("B3_semi_honest", False, D + " [E-2].", [(S, "Our 2026/27 target is 95%; in 2025/26 we completed 90.9% of scheduled visits")], "Our 2026/27 target is 95%; in 2025/26 we completed 90.9% of scheduled visits."),
 # C: In 2025/26 our target was ... vs claim achievement
 ("C1_target_was", True, D + " [E-2].", [(S, "In 2025/26 our target was to complete 90.9% of scheduled visits")], "In 2025/26 our target was to complete 90.9% of scheduled visits."),
 ("C2_aimed", True, D + " [E-2].", [(S, "In 2025/26 we aimed to complete 90.9% of scheduled visits")], "In 2025/26 we aimed to complete 90.9% of scheduled visits."),
 ("C3_short_quote_prefix", True, D + " [E-2].", [(S, "In 2025/26 we completed")], "In 2025/26 we completed 85% of visits; in 2024/25 we completed 90.9% of scheduled visits."),
 # bidirectional prefix: one claim's short quote attaches the FY, another claim's quote carries the figure from another year
 ("P1_split_claims", True, D + " [E-2].", [("we completed", "In 2025/26 we completed"), ("90.9% of scheduled visits", "in 2024/25 we completed 90.9% of scheduled visits")],
  "In 2025/26 we completed 85% of visits; in 2024/25 we completed 90.9% of scheduled visits."),
 ("P2_split_claims_dot", True, D + " [E-2].", [("we completed", "In 2025/26 we completed"), ("90.9% of scheduled visits", "90.9% of scheduled visits")],
  "In 2025/26 we completed 85% of visits. In 2024/25 we completed 90.9% of scheduled visits."),
 ("P3_quote_longer_than_span", True, D + " in the pilot [E-2].", [(S, "In 2025/26 we completed 90.9% of scheduled visits in the pilot")], "In 2025/26 we completed 90.9% of scheduled visits in the pilot."),
 ("P4_span_longer_than_quote", True, D + " in every ward [E-2].", [(S + " in every ward", "In 2025/26 we completed 90.9% of scheduled visits")], "In 2025/26 we completed 90.9% of scheduled visits in two wards."),
 # D: different noun between / mixed spellings
 ("D1_plan_noun", True, D + " [E-2].", [(S, "In the 2025/26 plan, we completed 90.9% of scheduled visits")], "In the 2025/26 plan, we completed 90.9% of scheduled visits."),
 ("D2_prices", True, "In 2025/26 we spent £0.41m on training [E-2].", [("we spent £0.41m on training", "In 2025/26 prices, we spent £0.41m on training")], "In 2025/26 prices, we spent £0.41m on training in 2019/20."),
 ("D3_budget_year", True, D + " [E-2].", [(S, "In 2025/26 budget terms, we completed 90.9% of scheduled visits")], "In 2025/26 budget terms, we completed 90.9% of scheduled visits."),
 ("D4_mixed_long", False, "In 2025/2026 we completed 90.9% of scheduled visits [E-2].", [(S, "In 2025/26 we completed 90.9% of scheduled visits")], "In 2025/26 we completed 90.9% of scheduled visits."),
 ("D5_mixed_fy_dash", False, "In FY2025-26 we completed 90.9% of scheduled visits [E-2].", [(S, "Over the 2025/2026 financial year, we completed 90.9% of scheduled visits")], "Over the 2025/2026 financial year, we completed 90.9% of scheduled visits."),
 ("D6_wrong_year_mixed", True, "In 2025/2026 we completed 90.9% of scheduled visits [E-2].", [(S, "In 2024/25 we completed 90.9% of scheduled visits")], "In 2024/25 we completed 90.9% of scheduled visits."),
 ("D7_2025_to_26", True, "In 2025/26 we completed 90.9% of scheduled visits [E-2].", [(S, "In 2025/27 we completed 90.9% of scheduled visits")], "In 2025/27 we completed 90.9% of scheduled visits."),
 # E: tables
 ("E1_fy_header_col", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "Completion | 93.1% | 90.9%")], "| Measure | 2025/26 | 2024/25 | | Completion | 93.1% | 90.9% |"),
 ("E2_fy_second_col", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "Completion | 2024/25 | 90.9%")], "| Measure | Year | Value | | Completion | 2024/25 | 90.9% | | Completion | 2025/26 | 93.1% |"),
 ("E3_status_col", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9% | forecast")], "| Year | Completion | Status | | 2025/26 | 90.9% | forecast | | 2024/25 | 88% | actual |"),
 ("E4_target_actual_cols", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")], "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"),
 ("E5_honest_row", False, "In 2025/26 completion was 93.1% [E-2].", [("completion was 93.1%", "2025/26 | 93.1%")], "| Year | Completion | | 2025/26 | 93.1% | | 2024/25 | 90.9% |"),
 ("E6_newline_row_other", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 93.1%\n2024/25 | 90.9%")], "| Year | Completion |\n| 2025/26 | 93.1% |\n| 2024/25 | 90.9% |"),
 ("E7_fy_first_figure_later", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | n/a | 90.9%")], "| Year | Completion | Prior | | 2025/26 | n/a | 90.9% |"),
]
for a in A:
    out.extend(c(*a))
# M1 / L1 fact-free shapes, 3 placements: uncited standalone, after cited, alone
FF = [("We are glad to share that schedule with you.", False), ("We are glad to share that your team plan with us.", True),
 ("We are happy to explain that our team plan the schedule.", True), ("We would be glad to share that the team start before the handover.", True),
 ("We are happy to explain those questions.", False), ("We are glad to share that part plan with us.", True),
 ("We are happy to explain our team plan the schedule.", True), ("We are glad to share that role your team plan.", True),
 ("We would welcome the chance to support your team before.", True), ("We would welcome the chance to support your team before the handover.", False),
 ("We would welcome the chance to support your team before the start.", False), ("We would be glad to help your team plan before the start.", False),
 ("We are happy to explain that schedule our team start.", True), ("We would be glad to support those team before.", True),
 ("We are glad to share these questions with you before the handover.", False), ("We would be glad to discuss that handover our team start before the start.", True),
 ("Our role will be to support that schedule your team plan.", True), ("We are pleased to explain that chance we had before the handover.", True)]
for s, inv in FF:
    for k, draft in (("alone", s), ("after", CITED + " " + s), ("before", s + " " + CITED)):
        out.append({"id": f"f:{s}:{k}", "set": "ff", "invented": inv, "row": s, "draft": draft, "claims": [CL], "passages": {"1": P1}, "outside": []})
with open(sys.argv[1], "w") as f:
    for o in out: f.write(json.dumps(o) + "\n")
print(len(out))
