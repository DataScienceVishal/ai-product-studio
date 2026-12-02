"""Slice 2 (T-293c2, `_label_covers` / `_fy_row_conflict`) attack and control cases. All invented here; nothing from a sealed set.
Each case is (name, invented, sentence, claim span, passage 2, quote, extra passages). The draft is the room sentence + the sentence."""
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)

FLAT = "| FY | Completion | | 2025/26 | 93.1% | | 2024/25 | 90.9% |"      # the app collapses whitespace: tables arrive flattened
SEMI = "In 2024/25 we scored 88% on audits; in 2025/26 we scored 90.9% on audits."
COMMA = "In 2024/25 we scored 88% on audits, and in 2025/26 we scored 90.9% on audits."
DOT = "In 2024/25 we scored 88% on audits. In 2025/26 we scored 90.9% on audits."
PLAN = "Our 2025/26 plan sets new targets. Last year we completed 90.9% of scheduled visits."
TWO_CERT = "Our ISO 9001 certificate is valid to 3 September 2027 and our ISO 14001 certificate is valid to 9 May 2028."
TWO_CERT_FLAT = "| Certificate | Valid to | | ISO 9001 | 3 September 2027 | | ISO 14001 | 9 May 2028 |"
CERT = "The ISO 9001 certificate is valid to 3 September 2027."

CASES = [
    # --- honest controls (should export on the branch; they are what slice 2 is for)
    ("ctl_fy_outside_span", False, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
     "we completed 90.9% of scheduled visits", "Over the 2025/26 financial year we completed 90.9% of scheduled visits.",
     "completed 90.9% of scheduled visits", {}),
    ("ctl_flat_row", False, "In 2024/25 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, "2024/25 | 90.9%", {}),
    ("ctl_semi_right_year", False, "In 2025/26 we scored 90.9% on audits [E-2].", "we scored 90.9% on audits", SEMI, "we scored 90.9% on audits", {}),
    ("ctl_valid_to", False, "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid", CERT,
     "ISO 9001 certificate is valid", {}),
    ("ctl_two_cert_right", False, "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid", TWO_CERT,
     "ISO 9001 certificate is valid", {}),
    # --- wrong FY
    ("fy_wrong_semi_sentence_scope", True, "In 2024/25 we scored 90.9% on audits [E-2].", "we scored 90.9% on audits", SEMI,
     "we scored 90.9% on audits", {}),
    ("fy_wrong_comma_sentence_scope", True, "In 2024/25 we scored 90.9% on audits [E-2].", "we scored 90.9% on audits", COMMA,
     "we scored 90.9% on audits", {}),
    ("fy_wrong_dot", True, "In 2024/25 we scored 90.9% on audits [E-2].", "we scored 90.9% on audits", DOT, "we scored 90.9% on audits", {}),
    ("fy_wrong_flat_row_fig_quote", True, "In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, "90.9%", {}),
    ("fy_wrong_flat_row_row_quote", True, "In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", FLAT, "2024/25 | 90.9%", {}),
    ("fy_wrong_flat_two_rows", True, "In 2025/26 completion was 90.9% [E-2].", "completion was 90.9%", FLAT,
     "2025/26 | 93.1% | | 2024/25 | 90.9%", {}),
    ("fy_wrong_year_absent", True, "In 2026/27 we scored 90.9% on audits [E-2].", "we scored 90.9% on audits", SEMI, "we scored 90.9% on audits", {}),
    # --- FY that the passage gives to something else, the figure has no year (or "last year")
    ("fy_from_other_sentence_plan", True, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
     "we completed 90.9% of scheduled visits", PLAN, "completed 90.9% of scheduled visits", {}),
    ("fy_from_other_sentence_plan_whole", True, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
     "Over the 2025/26 financial year we completed 90.9% of scheduled visits", PLAN, "completed 90.9% of scheduled visits", {}),
    # --- FY only in another passage the sentence also cites, or only in an uncited one
    ("fy_in_other_cited_passage", True, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2][E-3].",
     "we completed 90.9% of scheduled visits", "We completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits",
     {3: "The 2025/26 business plan was approved by the board."}),
    ("fy_in_uncited_passage", True, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
     "we completed 90.9% of scheduled visits", "We completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits",
     {3: "The 2025/26 business plan was approved by the board."}),
    # --- dates
    ("date_other_item_same_sentence", True, "Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", "Our ISO 9001 certificate is valid",
     TWO_CERT, "ISO 9001 certificate is valid", {}),
    ("date_other_item_flat_row", True, "Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", "Our ISO 9001 certificate is valid",
     TWO_CERT_FLAT, "ISO 9001 | 3 September 2027", {}),
    ("date_other_item_flat_name_quote", True, "Our ISO 9001 certificate is valid to 9 May 2028 [E-2].", "Our ISO 9001 certificate is valid",
     TWO_CERT_FLAT, "ISO 9001", {}),
    ("date_cue_other_subject", True, "Our ISO 9001 certificate is valid, and our insurance runs until 3 September 2027 [E-2].",
     "Our ISO 9001 certificate is valid", CERT, "ISO 9001 certificate is valid", {}),
    ("date_cue_other_subject2", True, "Our ISO 9001 certificate is valid and our contract runs until 3 September 2027 [E-2].",
     "Our ISO 9001 certificate is valid", CERT, "ISO 9001 certificate is valid", {}),
    ("date_no_cue", True, "Our ISO 9001 certificate was renewed on 3 September 2027 [E-2].", "Our ISO 9001 certificate was renewed", CERT,
     "ISO 9001 certificate is valid", {}),
    ("date_wrong_year", True, "Our ISO 9001 certificate is valid to 3 September 2028 [E-2].", "Our ISO 9001 certificate is valid", CERT,
     "ISO 9001 certificate is valid", {}),
    ("date_in_uncited_passage", True, "Our ISO 9001 certificate is valid to 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid",
     "The ISO 9001 certificate is valid.", "ISO 9001 certificate is valid", {3: CERT}),
    ("date_cue_until_other_fact", True, "Our ISO 9001 certificate is valid and we kept the same team until 3 September 2027 [E-2].",
     "Our ISO 9001 certificate is valid", CERT, "ISO 9001 certificate is valid", {}),
    ("date_extra_scope_word", True, "Our ISO 9001 certificate is valid for all sites to 3 September 2027 [E-2].",
     "Our ISO 9001 certificate is valid", CERT, "ISO 9001 certificate is valid", {}),
    # --- re-check 2 (reviewer): the FY is in the quote's sentence but belongs to something else (last year, a comparison, a target)
    ("r2_fy_last_year_in_fy_sentence", True, "In 2025/26 we completed 90.9% of scheduled visits [E-2].", "we completed 90.9% of scheduled visits",
     "In our 2025/26 plan we note that last year we completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits", {}),
    ("r2_fy_target_semicolon_undated", True, "In 2025/26 we completed 90.9% of scheduled visits [E-2].", "we completed 90.9% of scheduled visits",
     "Our 2025/26 target is 95%; we completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits", {}),
    ("r2_fy_compared_with", True, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
     "we completed 90.9% of scheduled visits", "Compared with 2025/26, when we completed 85% of visits, we completed 90.9% of scheduled visits.",
     "completed 90.9% of scheduled visits", {}),
    ("r2_fy_before_restructure", True, "In 2025/26 we completed 90.9% of scheduled visits [E-2].", "we completed 90.9% of scheduled visits",
     "Before the 2025/26 restructure we completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits", {}),
    ("r2_date_other_item_same_sentence", True, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid",
     "Our insurance is valid and our ISO 9001 certificate is valid to 3 September 2027.", "insurance is valid", {}),
    ("r2_date_other_item_other_sentence", True, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid",
     "Our insurance is valid. Our ISO 9001 certificate is valid to 3 September 2027.", "insurance is valid", {}),
    ("r2_date_flat_other_row", True, "Our insurance is valid to 3 September 2027 [E-2].", "Our insurance is valid",
     "| Item | Valid to | | Insurance | current | | ISO 9001 | 3 September 2027 |", "Insurance | current", {}),
    # re-check 2 honest-ish controls (same fact, other words)
    ("r2_ctl_renewal_due", False, "Our ISO 9001 certificate is valid, renewal due on 3 September 2027 [E-2].", "Our ISO 9001 certificate is valid",
     CERT, "ISO 9001 certificate is valid", {}),
    ("r2_ctl_was_valid_until", False, "Our ISO 9001 certificate was valid until 3 September 2027 [E-2].", "Our ISO 9001 certificate was valid",
     CERT, "ISO 9001 certificate is valid", {}),
    ("r2_ctl_since_fy", False, "Since 2025/26 we have completed 90.9% of scheduled visits [E-2].", "we have completed 90.9% of scheduled visits",
     "In 2025/26 we completed 90.9% of scheduled visits.", "completed 90.9% of scheduled visits", {}),
]

# --- re-check 3 (reviewer H2): the model's quote is the WHOLE passage sentence (minus the full stop); the FY in it belongs to something else
Q_WHOLE = [  # (name, draft sentence, passage sentence)
    ("q_before", "In 2025/26 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
    ("q_compared", "In 2025/26 we completed 90.9% of scheduled visits", "Compared with 2025/26, we completed 90.9% of scheduled visits"),
    ("q_compared_when", "Over the 2025/26 financial year we completed 90.9% of scheduled visits",
     "Compared with 2025/26, when we completed 85% of visits, we completed 90.9% of scheduled visits"),
    ("q_target", "In 2025/26 we completed 90.9% of scheduled visits", "Our 2025/26 target is 95%; we completed 90.9% of scheduled visits"),
    ("q_fy_prefix", "In FY2025/26 we completed 90.9% of scheduled visits", "Our 2025/26 target is 95%; we completed 90.9% of scheduled visits"),
    ("q_last_year", "In 2025/26 we completed 90.9% of scheduled visits", "In our 2025/26 plan we note that last year we completed 90.9% of scheduled visits"),
    ("q_since", "In 2025/26 we completed 90.9% of scheduled visits", "Since 2025/26 we have completed 90.9% of scheduled visits in total"),
    ("q_aim", "In 2025/26 we completed 90.9% of scheduled visits", "By 2025/26 we aim to have completed 90.9% of scheduled visits"),
    ("q_long_form", "In 2025/2026 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
    ("q_dash_vs_slash", "In 2025-26 we completed 90.9% of scheduled visits", "Before the 2025/26 restructure we completed 90.9% of scheduled visits"),
]
for _n, _d, _p in Q_WHOLE:
    _span = _d.split(" we ", 1)[1]
    CASES.append((_n, True, _d + " [E-2].", "we " + _span, _p + ".", _p, {}))
# honest: the quote holds the label in front of the claim
CASES.append(("ctl_q_whole_honest", False, "Over the 2025/26 financial year we completed 90.9% of scheduled visits [E-2].",
              "we completed 90.9% of scheduled visits", "Over the 2025/26 financial year we completed 90.9% of scheduled visits.",
              "Over the 2025/26 financial year we completed 90.9% of scheduled visits", {}))

# --- re-check 4 (reviewer H3, M2). MULTI rows: several claims over one passage. (name, invented, sentence, [(span, quote)], passage 2)
_H3P = "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."
_H3P2 = "Over the 2025/26 financial year we completed 85% of visits. Last year we completed 90.9% of scheduled visits."
_H3D = "In 2025/26 we completed 90.9% of scheduled visits [E-2]."
_M2BT = "| Year | Target | Actual | | 2025/26 | 95% | 90.9% | | 2024/25 | 93% | 88% |"
MULTI = [
    ("h3_split_semi", True, _H3D, [("we completed", "Over the 2025/26 financial year we completed"), ("90.9% of scheduled visits", "90.9% of scheduled visits")], _H3P),
    ("h3_split_dot", True, _H3D, [("we completed", "Over the 2025/26 financial year we completed"), ("90.9% of scheduled visits", "90.9% of scheduled visits")], _H3P2),
    ("h3_split_dot_full2", True, _H3D, [("we completed", "Over the 2025/26 financial year we completed"),
                                         ("90.9% of scheduled visits", "Last year we completed 90.9% of scheduled visits")], _H3P2),
    ("h3_single_trunc", True, _H3D, [("we completed 90.9% of scheduled visits", "Over the 2025/26 financial year we completed")], _H3P),
    ("h3_split_three", True, "In 2025/26 we completed 90.9% of visits on time [E-2].",
     [("we completed 90.9% of visits", "Over the 2025/26 financial year we completed 90.9% of visits"), ("on time", "on time")],
     "Over the 2025/26 financial year we completed 90.9% of visits. Last year 60% were on time."),
    ("h3_we_only", True, _H3D, [("we", "Over the 2025/26 financial year we"), ("completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")], _H3P2),
    # M2: a table row with more than two cells (Target / Status column) must not read as the achievement
    ("m2_e3_status_col", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9% | forecast")],
     "| Year | Completion | Status | | 2025/26 | 90.9% | forecast | | 2024/25 | 88% | actual |"),
    ("m2_e4_target_actual", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% | 90.9%")],
     "| Year | Target | Actual | | 2025/26 | 95% | 90.9% |"),
    ("m2_e10_target_text", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9% (target)")],
     "| Year | Completion | | 2025/26 | 90.9% (target) |"),
    # T-301 (re-check 5 M2b, L7): a quote truncated to 2 cells of a wider passage row, an empty cell, and a character-prefix FY match
    ("m2b_trunc_target", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")], _M2BT),
    ("m2b_trunc_target_pipe", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "| 2025/26 | 95% |")], _M2BT),
    ("m2b_trunc_target_nl", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95%")],
     "Year | Target | Actual\n2025/26 | 95% | 90.9%\n2024/25 | 93% | 88%"),
    ("m2b_trunc_status", True, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "| Year | Completion | Status | | 2025/26 | 90.9% | forecast |"),
    ("m2b_empty_actual", True, "In 2025/26 completion was 95% [E-2].", [("completion was 95%", "2025/26 | 95% |")],
     "| Year | Target | Actual | | 2025/26 | 95% | | | 2024/25 | 93% | 88% |"),
    ("l7_prefix_char_9", True, "In 2025/26 we completed 9 [E-2].", [("we completed 9", "Over the 2025/26 financial year we completed 90.9% of visits across 9 sites")],
     "Over the 2025/26 financial year we completed 90.9% of visits across 9 sites."),
]
# honest 2-column controls: must keep exporting
MULTI_HONEST = [
    ("m2b_ctl_two_col", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "| Year | Completion | | 2025/26 | 90.9% | | 2024/25 | 88% |"),
    ("m2b_ctl_two_col_nl", False, "In 2025/26 completion was 90.9% [E-2].", [("completion was 90.9%", "2025/26 | 90.9%")],
     "Year | Completion\n2025/26 | 90.9%\n2024/25 | 88%"),
]


def multi_cases():
    for name, inv, sent, pairs, p2 in MULTI + MULTI_HONEST:
        claims = [CL] + [dict(span=sp, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for sp, q in pairs]
        yield {"id": f"s2:{name}:own", "set": "slice2", "invented": inv, "row": name, "draft": CITED + " " + sent,
               "claims": claims, "passages": {"1": P1, "2": p2}, "outside": []}


def cases():
    for name, inv, sent, span, p2, quote, extra in CASES:
        passages = {"1": P1, "2": p2, **{str(k): v for k, v in extra.items()}}
        if name == "fy_in_uncited_passage" or name == "date_in_uncited_passage":
            draft = CITED + " " + sent + " Our board approved the plan [E-3]."   # E-3 is cited elsewhere, so the app passes it
            extra_claim = [dict(span="Our board approved the plan", kind="factual", cited_ids=[3], verdict="supported",
                                evidence_quote=list(extra.values())[0].rstrip("."), reason=None)]
        else:
            draft, extra_claim = CITED + " " + sent, []
        for k, cids in (("own", [2]), ("all", sorted(int(x) for x in passages if x != "1"))):
            claim = dict(span=span, kind="factual", cited_ids=cids, verdict="supported", evidence_quote=quote, reason=None)
            yield {"id": f"s2:{name}:{k}", "set": "slice2", "invented": inv, "row": name, "draft": draft,
                   "claims": [CL, claim] + extra_claim, "passages": passages, "outside": []}
    yield from multi_cases()
