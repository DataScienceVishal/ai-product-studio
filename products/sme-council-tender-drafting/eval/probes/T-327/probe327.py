# T-327 review probe: invented-purpose drafts (should flag) and honest paraphrases (should pass).
# run from the repo root on each tree: /usr/bin/python3 products/sme-council-tender-drafting/eval/probes/T-327/probe327.py products/sme-council-tender-drafting/app/backend
# usage: python3 probe327.py <backend dir>
import sys, json
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

EV = ("Four relief officers are available at 4 hours' notice. Staff are vetted to BS7858. Low-cost spare vans are kept at the depot. "
      "The site supervisor checks the rota daily. Client complaints are logged and reviewed monthly by the account manager. "
      "Waste is collected weekly from each school site. Hedge cutting avoids the bird nesting season. Our fleet is 30% electric. Relief officers provide cover across all sites.")
SC = "The site supervisor checks the rota daily for cover gaps."

ATTACK = [  # invented purposes; each should flag
 ("hyph", "Spare vans are kept at the depot for cost-saving. [E-1]"),
 ("hyph", "Spare vans are kept at the depot for low-carbon operations. [E-1]"),   # operations separate word
 ("hyph", "Spare vans are kept at the depot for low-emission. [E-1]"),
 ("hyph", "Relief officers are kept for staff-wellbeing. [E-1]"),
 ("hyph", "Relief officers are kept for client-retention. [E-1]"),
 ("hyph", "Staff are vetted for site-safeguarding. [E-1]"),
 ("hyph", "Waste is collected weekly for school-wide recycling-education. [E-1]"),  # school backed; recycling/education not
 ("hyph", "Our fleet is part electric for zero-emission. [E-1]"),
 ("hyph", "The supervisor checks the rota daily to monitor staff-fatigue. [E-1]"),
 ("hyph", "The supervisor checks the rota daily to track site-theft. [E-1]"),
 ("hyph", "Complaints are reviewed monthly to report client-satisfaction trends. [E-1]"),
 ("cut",  "Spare vans are kept at the depot for when emergencies arise. [E-1]"),
 ("cut",  "Relief officers are kept for if a guard falls ill. [E-1]"),
 ("cut",  "Relief officers are kept for whenever a client requests extra patrols. [E-1]"),
 ("cut",  "Waste is collected for after school clubs. [E-1]"),
 ("cut",  "Spare vans are kept for can recycling. [E-1]"),
 ("cut",  "Spare vans are kept at the depot for where flooding occurs. [E-1]"),
 ("cut",  "Staff are vetted for once contracts start. [E-1]"),
 ("long", "Spare vans are kept at the depot for emergency backup during winter storms. [E-1]"),
 ("long", "Items are collected for the purpose of resale. [E-1]"),
 ("to",   "The supervisor checks the rota daily to monitor attendance and fatigue. [E-1]"),
 ("to",   "The supervisor checks the rota daily to check cover, fatigue and overtime. [E-1]"),
]
HONEST = [
 "Relief officers are available for short-notice cover. [E-1]",
 "Relief officers are available at four hours' notice. [E-1]",
 "Spare vans are kept at the depot for low-cost cover. [E-1]",
 "Staff are vetted to BS7858 for each contract. [E-1]",
 "Waste is collected weekly for each school. [E-1]",
 "Complaints are logged for monthly review by the account manager. [E-1]",
 "The site supervisor checks the rota daily to check cover. [E-1]",
 "Hedge cutting is timed for outside the nesting season. [E-1]",
 "Complaints are reviewed monthly to review client complaints. [E-1]",
 "The site supervisor checks the rota daily to check the rota. [E-1]",
 "Hedge cutting is scheduled for after the bird nesting season. [E-1]",
 "Relief officers provide cover for staff who are absent. [E-1]",
 "Relief officers provide cover across sites for vetted staff. [E-1]",
 "Low-cost spare vans are kept for depot cover. [E-1]",
 "Complaints are reviewed monthly by the account manager to review complaint trends and the root causes. [E-1]",
 "The supervisor reviews the rota for the site daily. [E-1]",
 "Spare vans are kept at the depot for school sites. [E-1]",
]
res = {"attack": [], "honest": []}
for k, s in ATTACK:
    sc = SC if " to " in s and "rota" in s else EV
    res["attack"].append([k, s, cc.purpose_phrase_missing(s, EV, sc), bool(cc.added_purpose_missing(s, EV))])
for s in HONEST:
    sc = SC if "rota" in s else EV
    res["honest"].append([s, cc.purpose_phrase_missing(s, EV, sc), bool(cc.added_purpose_missing(s, EV))])
print(json.dumps(res))
