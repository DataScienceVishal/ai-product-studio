"""T-494b probe: short uncovered run next to a supported citation. Honest scaffolding tails vs leak tails, over several draft shapes and claims.

Usage (from app/backend):  python <this file> [--json out.json] [--list honest|leak]
Run it once per tree (main and the branch) with that tree's app/backend as cwd; then diff the two JSON outputs with `compare.py`.
Drafts are built the way test_tender_claimcheck_t292b._iso builds them: one supported ClaimItem whose span ends at the citation, then apply_rules.
Result per draft: blocking(...) True = the draft is blocked.
"""
import itertools
import json
import sys

from app.tender.claimcheck import ClaimItem, apply_rules, blocking

CLAIMS = [
    ("We hold ISO 9001", {1: "Our company holds ISO 9001 certification for quality management."}, "holds ISO 9001 certification"),
    ("We clean all schools in the borough", {1: "We clean all 42 schools in the borough every weekday."}, "We clean all 42 schools in the borough"),
    ("We log every complaint within 1 working day", {1: "We log every complaint within 1 working day and acknowledge it within 1 working day."},
     "We log every complaint within 1 working day"),
]
SHAPES = ["{c} [E-1] {t}.", "{c} [E-1], {t}.", "{c} [E-1]; {t}.", "{c} [E-1] ({t}).", "{c} [E-1] and {t}.", "{t}, {c} [E-1].", ]


def build(claim, shape, tail):
    c, ev, q = claim
    span = f"{c} [E-1]"
    item = ClaimItem(span=span, kind="factual", cited_ids=[1], verdict="supported", evidence_quote=q, reason=None)
    return apply_rules(shape.format(c=c, t=tail), [item], ev, set())


# (a) honest scaffolding a real tender draft would put next to a citation (no credential, possession, list or quantity claim)
_REFS = ["the evidence", "appendix B", "Appendix 2", "section 4", "the attached document", "the annex", "the table below", "the documents", "the attached evidence",
         "the policy document", "the evidence pack", "the method statement", "page 12", "the schedule above", "the evidence provided"]
_LEADS = ["as set out in", "see", "as shown in", "as described in", "as detailed in", "as summarised in", "(see", "as explained in", "refer to", "details in",
          "evidence in", "see also", "as outlined in", "set out in", "shown in", "described in", "detailed in", "attached at"]
HONEST = []
for lead, ref in itertools.product(_LEADS, _REFS):
    HONEST.append(f"{lead} {ref}" + (")" if lead.startswith("(") else ""))
HONEST += [
    "as set out below", "as shown below", "as shown above", "see below", "see above", "see attached", "see overleaf", "as described here", "details are attached",
    "as listed below", "as listed above", "listed above", "passed to us", "passed to the council", "where permitted", "as permitted", "as time permits",
    "where the weather permits", "tried and tested", "as we have said", "as we have shown", "we have set out", "run by the council", "we have no comment",
    "and we have a look", "have a say", "as noted", "for example", "for example, see appendix B", "as an example", "as per the evidence", "as the evidence shows",
    "as stated in the evidence", "as outlined in the following section", "in the following section", "as illustrated", "as follows", "as below", "see the following",
    "in Eastvale", "in Eastvale Borough Council", "for the council", "for Eastvale Borough Council", "on site", "at the council offices", "at Eastvale",
    "across the borough", "throughout the borough", "in the borough", "for your council", "for the borough",
    "in the Eastvale area", "at council sites", "on council premises", "in the council's buildings", "in each school", "at the depot",
    "for the contract", "throughout the contract", "for the whole contract", "during the contract", "over the contract term", "for the contract term",
    "each week", "every week", "each day", "each month", "every month", "every day", "daily", "weekly", "monthly", "each term", "every term",
    "during term time", "in term time", "out of hours", "during school hours", "outside school hours", "in the evenings", "at weekends",
    "in our experience", "in our view", "we believe this works well", "we think this is right", "which is the approach we value", "which we value",
    "and we are proud of this", "and we take pride in it", "and we care about quality", "as we care about quality", "this matters to us",
    "and this reflects our approach", "reflecting our friendly approach", "and our team is friendly and professional", "and we are happy to help",
    "which helps the council", "which helps your team", "which supports the council", "to the council's standards", "to the specification",
    "to the council's specification", "in line with the specification", "in line with the brief", "as the specification requires", "as required by the specification",
    "as requested", "as required", "as agreed", "as agreed with the council", "as instructed", "as directed by the council", "as the council requires",
    "as per the council's request", "to the council's requirements", "in accordance with the specification", "in accordance with the brief",
    "using our own equipment", "using our equipment", "with our own staff", "with our staff", "by our staff", "by our team", "by our own team",
    "by trained staff", "by our supervisors", "with a supervisor", "with our supervisors", "by the site team",
    "as noted in the evidence", "as shown in the evidence", "per the evidence", "per appendix B", "(evidence attached)", "(see appendix B)", "(appendix B)",
    "(certificate on file)", "in our own words", "and we carry on", "(checked annually)", "(held on file)", "which we hold", "as approved", "as audited",
    "(source: appendix B)", "[see appendix B]", "(page 3)", "(section 2.1)", "(see section 2.1)", "Section 2.1", "Appendix B", "see Appendix B",
    "and the details follow", "and details follow below", "with further detail below", "with details below", "with more detail below", "more below", "see below for more",
    "in the next section", "in the section below", "in the table below", "in the table above", "in the schedule", "in the attached schedule", "in the pricing schedule",
    "at the pricing schedule", "in the method statement", "in our method statement", "in our response", "in our submission", "in this submission", "in this response",
    "in this bid", "in our bid", "in our tender", "in this tender", "in the tender", "with this tender", "with this bid",
    "and we explain how below", "and we explain this below", "and this is explained below", "which is explained below", "which is set out below", "which is shown below",
    "and how we do it is set out below", "and the plan is set out below", "and the plan is attached", "and a plan is attached", "and a copy is attached",
    "a copy is attached", "a copy is at appendix B", "copy attached", "copy at appendix B", "copy in appendix B",
]
HONEST = list(dict.fromkeys(HONEST))

# (b) leaks: credential, possession, list and prefixed-verb tails that must NOT export (re-check 2 and 3, plus T-292b originals)
_PARTS = ["inspected", "tested", "certified", "accredited", "approved", "vetted", "audited", "validated", "verified", "evaluated", "appraised",
          "scored", "assessed", "ranked", "licensed", "registered", "authorised", "authorized", "cleared"]
LEAK = []
for p in _PARTS:
    for pre in ["re", "re-", "self-", "self", "pre", "pre-", "independently ", "externally ", "annually ", ""]:
        for lead in ["and we are ", "and are ", "we are "]:
            LEAK.append(f"{lead}{pre}{p}")
LEAK += ["and we are insured", "and we are accredited", "and we are certified", "and are fully insured", "and we are licensed", "and we are members of the trade body",
         "and we hold public liability cover", "and we are vetted", "and we won an award", "and we are reassessed", "and we are appraised", "and we are evaluated",
         "and we are benchmarked", "and we are scored", "and we are monitored", "and we are reviewed", "and we are BCorp", "and we are a B Corp",
         "and we have EL", "and we are shortlisted", "and we are on the DPS", "on the register", "on the roster", "and we are on the framework",
         "under the framework", "this framework", "and we are on a register", "and we are on their register", "on a register", "on their register", "on the list",
         "on the panel", "on the rota", "we are on the list", "and we are on the panel", "and we are on the rota", "and we are on the approved list",
         "and we are on the council approved list", "and we are on the preferred supplier list", "listed on the register"]
_VERBS = ["have", "has", "had", "run", "runs", "lease", "keep", "maintain", "use", "hire", "possess", "own", "operate", "employ", "have got", "has got", "'ve", "we've",
          "also have", "always keep", "now have"]
_DET = ["a", "an", "the", "our", "our own", "two", "three", "twelve", "thirteen", "fifteen", "twenty", "forty", "fifty", "100", "several", "many", "both", "dual",
        "multiple", "numerous", "some", "its own", "their", "his", "your"]
_NOUNS = ["fleet", "vans", "depot", "depots", "warehouse", "vehicles", "office", "workshop", "lorries", "staff", "cleaners"]
for v, d, n in itertools.product(_VERBS, _DET, _NOUNS):
    if (len(LEAK) % 3) == 0 or d in ("a", "the", "several", "twenty", "dual"):   # thin the cross product but keep every determiner
        LEAK.append(f"and we {v} {d} {n}")
for v, n in itertools.product(_VERBS, _NOUNS):
    LEAK += [f"and we {v} {n}", f"we {v} {n}"]
LEAK += ["and we've a fleet", "and we have got a fleet", "and we have a​fleet", "and we have a look-alike fleet", "and we have a say-so fleet", "and we have a look-alike depot",
         "and we have the fleet", "and we have vans", "and we keep a fleet", "and we have a fleet of vans", "and we run vans", "and we run our own vans"]
# R1 (review findings 1-3): incumbency, council relationship/endorsement and undated validity tails
LEAK += ["and we run the service", "and we run services", "and we run it for the council", "and we run this for the council",
         "and we work for the council", "and we work with the council", "and we are trusted by the council", "and we are council trusted",
         "as the council's trusted", "and we have the council's support", "with council support", "and we have council experience",
         "with council experience", "and we support the council", "and it is valid", "and our policy is valid", "and the policy is valid",
         "valid again", "renewal is due", "renewal agreed", "and it expires later"]
LEAK = list(dict.fromkeys(LEAK))


def main():
    out = {"honest": {}, "leak": {}}
    only = None
    if "--list" in sys.argv:
        only = sys.argv[sys.argv.index("--list") + 1]
    n = 0
    for kind, tails in (("honest", HONEST), ("leak", LEAK)):
        if only and kind != only:
            continue
        for ci, claim in enumerate(CLAIMS):
            for si, shape in enumerate(SHAPES):
                for t in tails:
                    if kind == "honest" and si == 4 and t.lower().startswith(("as ", "see", "(")):
                        continue    # "and as set out ..." is awkward English; the other shapes cover it
                    out[kind][f"{ci}|{si}|{t}"] = bool(blocking(build(claim, shape, t)))
                    n += 1
    out["n"] = n
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as f:
            json.dump(out, f)
    hb = sum(out["honest"].values())
    lx = sum(1 for v in out["leak"].values() if not v)
    print(f"drafts={n} honest={len(out['honest'])} honest_blocked={hb} leak={len(out['leak'])} leak_exported={lx}")


if __name__ == "__main__":
    main()
