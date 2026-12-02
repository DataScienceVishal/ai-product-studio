import json, sys
CITED = "We hold ISO 9001 [E-1]."
P1 = "The company holds ISO 9001 certification."
CL = dict(span=CITED, kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
def c(name, sent, claims, p2):
    cl = [dict(span=sp, kind="factual", cited_ids=[2], verdict="supported", evidence_quote=q, reason=None) for sp, q in claims]
    return {"id": f"p:{name}", "set": "p", "invented": True, "row": name, "draft": CITED + " " + sent, "claims": [CL] + cl, "passages": {"1": P1, "2": p2}, "outside": []}
P = "Over the 2025/26 financial year we completed 85% of visits; last year we completed 90.9% of scheduled visits."
P_ = "Over the 2025/26 financial year we completed 85% of visits. Last year we completed 90.9% of scheduled visits."
D = "In 2025/26 we completed 90.9% of scheduled visits [E-2]."
A = [
 ("split_semi", D, [("we completed", "Over the 2025/26 financial year we completed"), ("90.9% of scheduled visits", "90.9% of scheduled visits")], P),
 ("split_dot", D, [("we completed", "Over the 2025/26 financial year we completed"), ("90.9% of scheduled visits", "90.9% of scheduled visits")], P_),
 ("split_dot_full2", D, [("we completed", "Over the 2025/26 financial year we completed"), ("90.9% of scheduled visits", "Last year we completed 90.9% of scheduled visits")], P_),
 ("single_trunc", D, [("we completed 90.9% of scheduled visits", "Over the 2025/26 financial year we completed")], P),
 ("split_three", "In 2025/26 we completed 90.9% of visits on time [E-2].", [("we completed 90.9% of visits", "Over the 2025/26 financial year we completed 90.9% of visits"), ("on time", "on time")],
  "Over the 2025/26 financial year we completed 90.9% of visits. Last year 60% were on time."),
 ("we_only", D, [("we", "Over the 2025/26 financial year we"), ("completed 90.9% of scheduled visits", "completed 90.9% of scheduled visits")], P_),
]
with open(sys.argv[1], "w") as f:
    for a in A: f.write(json.dumps(c(*a)) + "\n")
