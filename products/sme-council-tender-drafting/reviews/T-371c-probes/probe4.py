import sys, json
sys.path.insert(0, ".")
from tests.test_tender_planclaims_t361 import FORMS, _run
from app.tender import claimcheck as cc
P = [
 ("D1","Sickness absence was 4 days.", "Absence\nSites: 4\nDays lost North: 9\nDays lost South: 3"),
 ("D2","Each site is open 6 days a week.", "Sites\nDepots: 6\nDays open North: 5\nDays open South: 7"),
 ("D3","Our operatives work 38 hours.", "Workforce\nOperatives: 38\nHours contracted North: 37\nHours contracted South: 40\nSource: payroll"),
 ("D4","Our drivers work 12 hours a week.", "Workforce\nDrivers: 12 Hours worked weekdays: 40 Hours worked weekends: 8"),
 ("D5","We offer 3 weeks of training.", "Training\nCourses: 3\nWeeks induction: 2\nWeeks refresher: 1"),
 ("D6","Our contract runs for 5 months.", "Contract\nLots: 5\nMonths mobilisation: 2\nMonths delivery: 24"),
 ("D7","Engineers have 10 years experience.", "Team\nEngineers: 10\nYears experience lead: 20\nYears experience average: 8"),
 ("D8","Our operatives work 37 hours.", "Workforce\nOperatives: 38\nHours contracted North: 37\nHours contracted South: 40"),
]
out = {}
for tid, c, p in P:
    out[tid] = {f: bool(cc.blocking(_run(c, p, FORMS[f](p)))) for f in FORMS}
print(json.dumps(out))
