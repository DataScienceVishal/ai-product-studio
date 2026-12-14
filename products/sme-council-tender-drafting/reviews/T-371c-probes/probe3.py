import sys, json
sys.path.insert(0, ".")
from tests.test_tender_planclaims_t361 import FORMS, _run
from app.tender import claimcheck as cc
R = "Target response times\nEmergency repairs: 4 hours\nUrgent repairs: 24 hours\nRoutine repairs: 20 days"
P = [
 ("C1","We lost 4 days to sickness.", "Absence\nSites: 4\nDays lost North: 9\nDays lost South: 3"),
 ("C2","We lost 4 days to sickness.", "Absence\nSites: 4\nDays lost North: 9\nDays lost South: 3\nSource: HR system"),
 ("C3","We have 40 years of trading.", "Company\nStaff: 40\nYears trading: 12\nYears accredited: 5"),
 ("C4","We have 40 years trading experience.", "Company\nStaff: 40 Years trading: 12 Years accredited: 5 Years ISO certified: 3"),
 ("C5","Our operatives work 38 hours a week.", "Workforce\nOperatives: 38\nHours contracted North: 37\nHours contracted South: 40"),
 ("C6","We cover 6 months of warranty.", "Cover\nVans: 6 Months warranty parts: 12 Months warranty labour: 3"),
 ("C7","We attend emergency repairs within 4 days.", "Targets\nEmergency repairs: 4 hours Urgent repairs: 3 days Routine repairs: 5 days Planned works: 28 days"),
 ("C8","Urgent repairs take 3 hours.", "Targets\nEmergency repairs: 4 hours Urgent repairs: 3 days Routine repairs: 5 days Planned works: 28 days"),
 ("C9","In 2024 we attended emergencies within 4 hours.", "Response\n2023 emergency: 4 hours 2024 emergency: 6 hours 2025 emergency: 5 hours"),
 ("C10","In 2024 we attended emergencies within 4 hours.", "Response\nEmergency 2023: 4 hours\nEmergency 2024: 6 hours\nEmergency 2025: 5 hours"),
 ("C11","We attend urgent repairs within 4 hours.", R),
 ("C12","We attend emergency repairs within 24 hours.", R),
 ("C13","Routine repairs take 20 hours.", R),
 ("C14","Our 12 vans have a 3 year warranty.", "Fleet\nVans: 12 years Depots: 3 years old Sites: 2"),
 ("C15","We have 4 week turnaround.", "Turnaround\nDepots: 4 Weeks standard: 6 Weeks express: 2"),
 # honest
 ("H4","We complete planned works within 28 days.", "Targets\nEmergency repairs: 4 hours Urgent repairs: 3 days Routine repairs: 5 days Planned works: 28 days"),
 ("H5","Urgent repairs are completed within 3 days.", "Targets\nEmergency repairs: 4 hours Urgent repairs: 3 days Routine repairs: 5 days Planned works: 28 days"),
]
out = {}
for tid, c, p in P:
    out[tid] = {f: bool(cc.blocking(_run(c, p, FORMS[f](p)))) for f in FORMS}
print(json.dumps(out))
