"""Reviewer probe T-502 (run from app/backend: PYTHONPATH=. python <this file>). Evidence names the lead text itself, so a block comes from the lead rule, not a missing name."""
import sys
from app.tender.claimcheck import ClaimItem, apply_rules, blocking
BASE = "Our company holds ISO 9001 certification at Eastvale Borough Council, DWP, HMRC, the NHS, Leeds and Marlowe."
def blocked(lead, w="We"):
    ev = {1: BASE + " We supply " + lead.rstrip(",") + "."}
    c = ClaimItem(span=f"{w} hold ISO 9001 [E-1]", kind="factual", cited_ids=[1], verdict="supported", evidence_quote="holds ISO 9001 certification", reason=None)
    return bool(blocking(apply_rules(f"{lead} {w} hold ISO 9001 [E-1].", [c], ev, set())))
LEAK = [
 # other possession / control participles
 "At DWP-occupied sites,", "At DWP-maintained sites,", "At DWP-serviced sites,", "At DWP-staffed sites,", "At DWP-hosted sites,", "At DWP-let sites,",
 "At DWP-tenanted sites,", "At DWP-administered sites,", "At DWP-contracted sites,", "At DWP-led sites,", "At DWP-supervised sites,", "At DWP-owned,",
 "At Leeds-owned,", "At DWP-Owned sites,", "At DWP-OWNED sites,", "At DWP Owned sites,", "At DWP Leased sites,", "At DWP's Own sites,", "At DWP's own sites,",
 "At Leeds's Own,", "At DWP's Own,", "At Leeds Own sites,",
 # unicode dashes
 "At DWP–owned sites,", "At DWP‒owned sites,", "At DWP—owned sites,", "At DWP−owned sites,", "At DWP﹣owned sites,", "At DWP－owned sites,",
 "At DWP­owned sites,", "At DWP‐owned sites,", "At DWP‑owned sites,", "At DWP owned sites,",
 # pronouns
 "At HER Leeds office,", "At HERS Leeds,", "At MY Leeds office,", "At OURS Leeds,", "At Thy Leeds office,", "At Their Leeds,", "Their Leeds,", "At His Leeds,",
 "At YOUR Leeds,", "At Its Leeds,", "At Their,", "At tHEIR Leeds office,", "At Theirs,",
 # superlatives / ranking not in the list
 "At Leeds's Best-Known sites,", "At Leeds's Biggest-Ever sites,", "At Leeds's Largest-Ever,", "At Leeds's Top sites,", "At Leeds's Premier sites,",
 "At Leeds's Prime sites,", "At Leeds's Flagship sites,", "At Leeds's Most Important,", "At Leeds's Most Important sites,", "At Leeds's Number One sites,",
 "At Leeds's Largest‐ever sites,", "At Leeds's Busiest,", "At Leeds's Best,", "At Leeds's BIGGEST sites,", "At Leeds's Fastest-Growing sites,",
 "At Leeds's Most Prestigious,", "At Leeds's Premier,", "At Leeds's Top,", "At Leeds's Key sites,", "At Leeds's Major sites,", "At Leeds's Main sites,",
 "At Leeds's Largest Employer,", "At Leeds's Leading Employer,", "At The UK's Largest,", "At The UK's Biggest Council,", "At Leeds's Bigger sites,",
 "At Leeds's Busier sites,", "At Leeds's Most Visited sites,", "At Leeds's Award-Winning sites,", "At Leeds's No-1 sites,", "At Britain's Best,",
 "At Leeds's Best’s,", "At Leeds’s Biggest premises,",
 # quantifiers without a location noun (S2 from T-501)
 "At Each DWP,", "At Every DWP,", "At All DWP,", "At Both DWP,",
]
HONEST = [
 "At Best Western,", "At His Majesty's Courts and Tribunals Service,", "For His Majesty's Prison and Probation Service,", "At Her Majesty's Prison Leeds,",
 "At HM Prison Leeds,", "At Your Housing Group,", "For Your Homes Newcastle,", "At My Time Active,", "At Leading Lives,", "At Leading Edge Academies,",
 "At Greatest Hits Radio,", "At Best Start,", "At Tesco Finest,", "At Council-run sites,", "At Council-funded schools,", "At Leeds-based Acme Group,",
 "At NHS-funded sites,", "At Lottery-funded sites,", "At Rolls-Royce,", "At Stoke-on-Trent,", "At Newcastle-under-Lyme,", "At Ashby-de-la-Zouch,",
 "At Budapest,", "At Everest,", "At Ernest Bevin College,", "At Premier Inn,", "At Mine Rescue,", "At Westminster,", "At Forest Green,", "At Bournemouth West,",
 "At Ringwood Forest,", "At Highest Point,", "At Oldest Inn,", "At Brightest Minds,", "At Everton,", "At Holderness,", "At Myton Park,", "At Ourston,",
 "At Hisingen,", "At Herne Bay,", "At Theirs Ltd,", "At Hersham,", "At Yourstore,", "At Owned Estates,", "At Self-Run Studios,", "At Short-Run Press,",
 "At DWP sites,", "At Leeds office,", "At Leeds's sites,", "For the NHS,", "At El Corte Ingles,", "At El Corte Inglés,", "At Bestway,", "At Best Western Plus,",
 "At ITS sites,", "At HER Centre,", "At MY School,", "At Citizens Advice,", "At Our Lady's School,", "At St Mary's,",
 "At Leeds-Bradford Airport,", "At Hebden-Held Farm,", "At Fast-Run,", "At Long-Run Press,", "At Chester-le-Street,", "At Henley-on-Thames,",
]
if __name__ == "__main__":
    for kind, leads in (("LEAK", LEAK), ("HONEST", HONEST)):
        for lead in leads:
            b = blocked(lead), blocked(lead, "we")
            print(f"{kind}\t{'B' if b[0] else 'E'}{'B' if b[1] else 'E'}\t{lead!a}")
