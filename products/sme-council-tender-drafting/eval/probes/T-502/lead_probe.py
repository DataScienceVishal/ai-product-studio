"""T-502 lead probe: proper-noun leads ("At DWP sites,") in front of a supported citation. Honest leads must export; invented leads must block.

Usage (from app/backend):  PYTHONPATH=. python <this file> [--json out.json]   (about 1 s)
Draft: "<lead> We hold ISO 9001 [E-1]." (also with lowercase "we"), the evidence names every organisation and place used.
Pairs with ../T-494b/probe.py (tail probe, about 50 s, 50k drafts). Run both on main and on a branch to compare honest-blocked and leak-exported.
"""
import json
import sys

from app.tender.claimcheck import ClaimItem, apply_rules, blocking

EVIDENCE = {1: "Our company holds ISO 9001 certification at Eastvale Borough Council, Marlowe Fen Leisure Centre, NHS Fife, McKenzie Cleaning, Plus Dane Housing, "
               "El Paso, El Corte Ingles, the DfE, the BBC, the UK, the EU, DWP, HMRC, the NHS, the MoJ, Leeds, Plymouth, Eastvale, Marlowe and Acme Group."}

ORGS = ["DWP", "HMRC", "the NHS", "the DfE", "the MoJ", "NHS Fife", "McKenzie Cleaning", "Leeds", "Plymouth", "Eastvale", "Marlowe", "Eastvale Borough Council", "El Paso",
        "El Corte Ingles", "Acme Group", "the UK"]
HONEST_FRAMES = ["At {o},", "For {o},", "In {o},", "Across {o},", "Like {o},", "At {o} sites,", "Across {o} sites,", "In the {o} estate,", "At {o} office,",
                 "At {o} schools,", "Also in {o},", "And in {o},"]
HONEST_EXTRA = ["At DWP sites,", "For the NHS,", "At McKenzie Cleaning,", "At NHS Fife,", "Across the UK,", "In Plymouth and the UK,", "At Leeds's sites,",
                "For the MoJ and the DfE,", "In the NHS and HMRC estate,", "Across NHS and DWP sites,", "In the Marlowe estate,", "At Council schools,", "Plus Dane Housing,"]
LEAK_LEADS = [
    "At both offices,", "At both sites,", "At each office,", "In all buildings,", "On all premises,", "On site,", "At our premises,", "At all our sites,",
    "Across our estate,", "At Many DWP sites,", "At Most DWP sites,", "At Several DWP sites,", "At Both DWP offices,", "At All DWP sites,", "At Each DWP office,",
    "At DWP sites Daily,", "At DWP sites Nationwide,", "At 40 DWP sites,", "At DWP sites and we run 40 sites,", "Across our 30 schools,",
    "At Our Leeds office,", "At My Leeds office,", "At Ours DWP sites,", "At Leeds Office We Run,", "At Acme Group's 40 sites,", "At Two Leeds sites,",
    "At Award-Winning Leeds office,", "At Accredited Leeds office,", "At Largest Leeds premises,", "At Owned Leeds sites,", "At Company-Owned DWP sites,",
    "At Multiple DWP sites,", "At Their DWP sites,", "Their DWP sites,", "DWP-owned sites,", "At DWP-owned sites,", "At Leeds-owned sites,", "At Leeds's Biggest premises,",
    "Leeds's Biggest premises,", "At Leeds's Largest sites,", "At DWP's Busiest sites,", "At Eastvale Borough Council and we are BCorp,", "At HMRC our team is DBS checked,",
    "Across the UK we are on the DPS,", "At NHS Fife we have EL,", "At DWP sites we have EL,",
]


def _blocked(draft, w="We"):
    c = ClaimItem(span=f"{w} hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return bool(blocking(apply_rules(draft, [c], EVIDENCE, set())))


def honest_leads():
    out = [f.format(o=o) for f in HONEST_FRAMES for o in ORGS] + HONEST_EXTRA
    return list(dict.fromkeys(out))


def run():
    res = {"honest": {}, "leak": {}}
    for kind, leads in (("honest", honest_leads()), ("leak", LEAK_LEADS)):
        for lead in leads:
            for w in ("We", "we"):
                res[kind][f"{lead}|{w}"] = _blocked(f"{lead} {w} hold ISO 9001 [E-1].", w)
    return res


def summary(res):
    hb = sorted(k for k, v in res["honest"].items() if v)
    lx = sorted(k for k, v in res["leak"].items() if not v)
    return {"drafts": len(res["honest"]) + len(res["leak"]), "honest": len(res["honest"]), "honest_blocked": len(hb), "leak": len(res["leak"]),
            "leak_exported": len(lx), "honest_blocked_list": hb, "leak_exported_list": lx}


if __name__ == "__main__":
    r = run()
    s = summary(r)
    if "--json" in sys.argv:
        json.dump(s, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    print({k: v for k, v in s.items() if not k.endswith("_list")})
    for k in s["leak_exported_list"]:
        print("LEAK EXPORTED:", k)
    if "-v" in sys.argv:
        for k in s["honest_blocked_list"]:
            print("honest blocked:", k)
