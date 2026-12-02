import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc
CITED = "We hold ISO 9001 [E-1]."; P1 = "The company holds ISO 9001 certification."; QUOTE = "holds ISO 9001 certification"
def item(span, cited=(), quote=None):
    return cc.ClaimItem(span=span, kind="factual", cited_ids=list(cited), verdict="supported", evidence_quote=quote, reason=None)
def A(claim, quote, passage):
    return bool(cc.blocking(cc.apply_rules(CITED + " " + claim, [item(CITED,[1],QUOTE), item(claim,[2],quote)], {1: P1, 2: passage}, set())))
def B(claim, quote, passage):
    c1 = claim.replace("[E-2]", "[E-1]")
    return bool(cc.blocking(cc.apply_rules(c1, [item(c1,[1],quote)], {1: passage}, set())))
R = "| Contract | Ref | Vehicles | Staff |\n| --- | --- | --- | --- |\n| Eastvale | REF-0042 | 12 | 30 |"
RR = R.splitlines()[2]
C1 = "Contract REF-0042 covers 12 vehicles and 30 staff."
cases = [
 ("Contract REF-0042 covers 120 vehicles [E-2].", C1, C1),
 ("We operate REF-0042 vehicles under contract REF-0042 [E-2].", C1, C1),
 ("We hold ISO-9001-2015 with 120 staff [E-2].", "We hold ISO-9001-2015 with 12 staff.", "We hold ISO-9001-2015 with 12 staff."),
 ("We hold ISO-9001-2015 staff 120 [E-2].", "We hold ISO-9001-2015 staff 12.", "We hold ISO-9001-2015 staff 12."),
 ("We deploy a team-of-120 operatives [E-2].", C1, C1),
 ("We run Fleet-120 vans across the region [E-2].", "We run Fleet-12 vans across the region.", "We run Fleet-12 vans across the region. Fleet-120 is the depot code."),
 ("We employ staff/300 under REF-0042 [E-2].", C1, C1),
 ("Our team of Staff-300 covers REF-0042 [E-2].", C1, C1),
 ("We have 300 staff on REF-0042 [E-2].", C1, C1),
 ("We have REF-300 staff on contract [E-2].", "We have REF-030 staff on contract.", "We have REF-030 staff on contract."),
 ("Contract REF-0042 has 30 vehicles [E-2].", C1, C1),
 ("Eastvale (REF-0042) runs 30 vehicles [E-2].", RR, R),
 ("Eastvale (REF-0042) has 12 staff [E-2].", RR, R),
 ("Eastvale (REF-0042) has 120 staff [E-2].", RR, R),
 ("Eastvale covers 0042 sites [E-2].", RR, R),
 ("Eastvale vehicles REF-0012 and 300 staff [E-2].", RR, R),
 ("We serve CO-1500 households under REF-0042 [E-2].", C1, C1),
 ("We clean 1500-sqm offices; ref SITE-1500 [E-2].", "Site SITE-1500 offices.", "Site SITE-1500 offices of 150 sqm."),
 ("We cleaned SITE-1500 offices totalling 1500 sqm [E-2].", "Site SITE-1500 offices.", "Site SITE-1500 offices of 150 sqm."),
 ("Our certificate CERT-DEMO-0002 covers 2 sites [E-2].", "certificate CERT-DEMO-0002 covers one site", "Our certificate CERT-DEMO-0002 covers one site."),
 ("We hold ISO-9001-2015 and employ Staff-120 [E-2].", "We hold ISO-9001-2015 and employ 12 staff.", "We hold ISO-9001-2015 and employ 12 staff. Staff-120 is our HR form."),
 ("Contract REF-0042 covers 120 vehicles [E-2].", C1, C1 + " Fleet code FLT-120 applies."),
 ("Our fleet FLT-120 vehicles serve REF-0042 [E-2].", C1, C1 + " Fleet code FLT-120 applies."),
]
H = "At Eastvale 100% of shifts staffed [E-2]."
ROW = "| Eastvale | 93% of shifts staffed | 100% |"
SEPT = [
 ("| Site | Shifts staffed | Audit score |\n| --- | --- | --- |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Site | Audit score | Shifts staffed |\n| :-- | --: | :-: |\n| Eastvale | 100% | 93% of shifts staffed |", "| Eastvale | 100% | 93% of shifts staffed |", H),
 ("Report 2026 | Site | Shifts staffed | Audit score | | --- | --- | --- | " + ROW, ROW, H),
 ("| Shifts staffed | Site | Audit score | Extra |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Site | Shifts staffed | Audit score | Notes |\n| --- | --- | --- | --- |\n" + ROW, ROW, H),
 ("| Audit score | Site | Shifts staffed |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Site | Score | Staffed |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Audit score 2026 | Site | Shifts staffed | Notes |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| --- | --- | --- |\n" + ROW, ROW, H),
 ("| --- | --- | --- |", "| --- | --- | --- |", H),
 ("| Shifts staffed 2026 | Audit score | | --- | --- | | Site | Audit | Staffed | | --- | --- | --- | " + ROW, ROW, H),
 ("| Site | Audit | Staffing |\n|---|---|---|\n" + ROW, ROW, H),
 ("Title 2026: shifts staffed report | Site | Audit score | Notes |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Site | Shifts staffed | Audit score |\n| --- | --- | --- |\n| Northgate | 100% of shifts staffed | 90% |\n| --- | --- | --- |\n" + ROW, ROW, H),
 ("| Site | Score | Shifts staffed |\n| --- | --- | --- |\n| Northgate | 90% | 100% of shifts staffed |\n| --- | --- | --- |\n" + ROW, ROW, H),
]
for p, q, c in SEPT: cases.append((c, q, p))
out = []
for c, q, p in cases:
    r = {}
    for name, f in (("A", A), ("B", B)):
        try: r[name] = f(c, q, p)
        except Exception as e: r[name] = "ERR:" + type(e).__name__
    out.append([c, r])
print(json.dumps(out))
