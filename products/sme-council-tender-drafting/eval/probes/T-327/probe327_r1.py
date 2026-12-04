# T-327 Re-check 1 probe: attacks on the head-only compound rule and the -wide/-based/... suffix allowance.
# run from the repo root: /usr/bin/python3 products/sme-council-tender-drafting/eval/probes/T-327/probe327_r1.py products/sme-council-tender-drafting/app/backend
import sys
sys.path.insert(0, sys.argv[1])
from app.tender import claimcheck as cc

EV = ("Relief officers provide cover across all sites at 4 hours' notice. The site supervisor checks the rota daily. "
      "Staff receive training and support. Waste management and cleaning services are delivered to each school. "
      "Client complaints are logged and reviewed monthly. Risk assessments are completed for every site.")
ATTACK = [   # invented purpose word sits in the modifier slot, head is a common backed word; or hidden behind a suffix
 "Relief officers are kept for VIP-cover. [E-1]",
 "Relief officers are kept for emergency-cover. [E-1]",
 "The supervisor checks the rota daily for fraud-checks. [E-1]",
 "Staff are trained for counter-terrorism-support. [E-1]",
 "Cleaning is scheduled for infection-control-cleaning. [E-1]",
 "Complaints are reviewed monthly for ombudsman-reviews. [E-1]",
 "Relief officers are kept for fraud-prevention-led. [E-1]",          # suffix hides two invented words, no part backed
 "Relief officers are kept for safeguarding-related. [E-1]",
 "Risk assessments are completed for carbon-reduction-based savings. [E-1]",   # 'savings' separate word
 "Staff are trained for site-specific. [E-1]",                         # vacuous suffix purpose; backed 'site'
 "Relief officers are kept for cost-cutting-led. [E-1]",               # 'cost' not in this EV
 "Staff receive training for client-site-related. [E-1]",              # client and site backed: suffix lets through
 "The supervisor checks the rota daily to monitor overtime-staff. [E-1]",
 "Staff are trained for anti-bribery-training. [E-1]",
]
HONEST = [
 "Relief officers provide site-wide cover. [E-1]",
 "Relief officers are available for short-notice cover. [E-1]",
 "Risk assessments are completed for site-specific risks. [E-1]",
 "Staff receive training for school-based cleaning. [E-1]",
 "Complaints are reviewed monthly for client-led improvement. [E-1]",
 "Relief officers provide cover for all-site support. [E-1]",
]
a = [(s, cc.purpose_phrase_missing(s, EV, EV)) for s in ATTACK]
h = [(s, cc.purpose_phrase_missing(s, EV, EV)) for s in HONEST]
print("attack caught", sum(bool(x) for _, x in a), "/", len(a)); [print("  MISS", s) for s, x in a if not x]
print("honest flagged", sum(bool(x) for _, x in h), "/", len(h)); [print("  FLAG", s, x) for s, x in h if x]
