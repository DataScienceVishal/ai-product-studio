import sys, json
sys.path.insert(0, ".")
from tests.test_tender_planclaims_t361 import FORMS, _run
from app.tender import claimcheck as cc
P = [
 ("A1","We run 4 vans.", "Fleet\nDepots: 4\nVans North: 12\nVans South: 9"),
 ("A2","We have 3 staff.", "Organisation\nSites: 3\nStaff North: 40\nStaff South: 45"),
 ("A3","We have 12 offices.", "Staff\nVans: 12 Offices Alpha: 3 Offices Beta: 2"),
 ("A4","We have 4 offices.", "Estate\nRegions: 4 Offices Alpha: 3 Offices Beta: 2"),
 ("A5","We employ 25 engineers.", "Workforce\nManagers: 25\nEngineers gas: 60\nEngineers electrical: 40"),
 ("A6","We hold 8 contracts.", "Portfolio\nBoroughs: 8\nContracts housing: 14\nContracts highways: 6"),
 ("A7","Our complaints target is 10 days.", "Service levels\nComplaints: 10 working days Stage two: 20 working days Stage three: 30 days"),
 ("A8","We completed 120 repairs.", "Year\nYears: 120 repairs 2023: 400 repairs 2024: 450"),
 ("A9","We attend emergency repairs within 4 hours.", "Target response times\nEmergency repairs: 4\nhours Urgent repairs: 24\nhours Routine repairs: 20 days"),
 ("A10","We have 5 depots.", "Fleet\nVans: 5 depots: 2 depots north: 3 depots south: 1"),
 ("A11","We have 2 managers.", "Team\nSites: 2 Managers North: 3 Managers South: 4 Managers East: 5"),
 ("A12","We have 30 vehicles.", "Assets\nStaff: 30 Vehicles owned: 12 Vehicles leased: 8"),
 # honest
 ("H1","Urgent repairs are attended within 24 hours.", "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days"),
 ("H2","We complete complaints stage one in 10 working days.", "Service levels\nStage one: 10 working days\nStage two: 20 working days"),
]
out = {}
for tid, c, p in P:
    out[tid] = {f: bool(cc.blocking(_run(c, p, FORMS[f](p)))) for f in FORMS}
print(json.dumps(out))
