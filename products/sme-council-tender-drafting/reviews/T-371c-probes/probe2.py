import sys, json
sys.path.insert(0, ".")
from tests.test_tender_planclaims_t361 import FORMS, _run
from app.tender import claimcheck as cc
F = "Fleet\nDepots: 4\nVans North: 12\nVans South: 9"
P = [
 ("B1","We run 4 vans.", F + " vans"),
 ("B2","We have 3 staff.", "Organisation\nSites: 3\nStaff North: 40\nStaff South: 45 total"),
 ("B3","We employ 25 engineers.", "Workforce\nManagers: 25\nEngineers gas: 60\nEngineers electrical: 40 (approx)"),
 ("B4","We run 4 vans.", F + "\nSource: fleet register 2025"),
 ("B5","We run 4 vans.", F + "\nAll vehicles are Euro 6 compliant."),
 ("B6","We run 4 vans.", F + "\n\nOur depots operate seven days a week."),
 ("B7","We run 4 vans.", F + " in total"),
 ("B8","We hold 8 contracts.", "Portfolio\nBoroughs: 8\nContracts housing: 14\nContracts highways: 6 (as at March)"),
 ("B9","We run 4 vans.", F + "\nVehicle policy\nAll vans are tracked."),
 ("B10","We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9\nVans East: 7 approx"),
 ("B11","We have 12 offices.", "Staff\nVans: 12 Offices Alpha: 3 Offices Beta: 2 Total headcount 140"),
 ("B12","We have 3 staff.", "Sites: 3 | Staff North: 40 | Staff South: 45 | Notes"),
 ("B13","We run 4 vans.", "Fleet summary. Depots: 4 Vans North: 12 Vans South: 9 Electric vans are on order."),
 # honest
 ("H1","Urgent repairs are attended within 24 hours.", "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days"),
 ("H3","We attend emergency repairs within 4 hours.", "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days\nSource: repairs policy"),
]
out = {}
for tid, c, p in P:
    out[tid] = {f: bool(cc.blocking(_run(c, p, FORMS[f](p)))) for f in FORMS}
print(json.dumps(out))
