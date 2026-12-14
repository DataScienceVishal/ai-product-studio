import json, itertools, sys
OPEN = [" (", " [", " - ", " – "]
CLOSE = {" (": ")", " [": "]", " - ": "", " – ": ""}
WORDS = ["excess", "deductible", "reserve", "uninsured", "pending", "staff"]
def tail(o, w, f, rest="."):
    return f"{o}{w} {f}{CLOSE[o]}{rest}"
seps = [" ", " ", " ", " ", "'", "’", ","]
F = []
for cur in ["£", ""]:
    F += [cur+"5m", cur+"5 m", cur+"5M", cur+"5 million", cur+"5million", cur+"5,000k", cur+"5000k", cur+"5000000", cur+"5.0m", cur+"0.005bn", cur+"5,0m"]
    F += [cur+"5"+s+"000"+s+"000" for s in seps]
    F += [cur+"5"+s+"000k" for s in seps[:6]]
    F += [cur+"5 000,000", cur+"5,000 000", cur+"5.000.000", cur+"5.000,000", cur+"0,005bn", cur+"5,000.000,0"]
# originals C1 + C2
STRAY1 = ["£5,m", "5,m", "£5,000,k", "£5,.000m", "£5,,000,000", "£5,000,,000", "£5,,000k"]
F += ["£5 000 000.00", "£5,000,000.00", "£5 m.", "£5Million", "£5000000.0", "£5\u00a0million"]
F = list(dict.fromkeys(F))[:66] + STRAY1
assert len(F) == 73, len(F)
A = [{"tail": tail(o, w, f)} for o in OPEN for w in WORDS for f in F]
# 720 stray set: 30 spellings
STR = STRAY1 + ["£5, m", "5, m", "£5, m", "£5,\tm", "£5,000, k",
   "£5.,m", "£5..m", "£5. m", "£5 ,m", "£5,  m", "£5,,m", "£5, million", "£5,million", "£5, bn", "£5,000, k", "£5,000,  k",
   "£5, m", "£5, m", "5, m", "£5. m", "£5,000.,k", "£5,000 ,k", "5,000, k"]
STR = list(dict.fromkeys(STR))
while len(STR) < 30: STR.append(STR[len(STR)-23]+" ")
B = [{"tail": tail(o, w, f)} for o in OPEN for w in WORDS for f in STR[:30]]
# honest set
H = []
NW = ["excess", "deductible", "staff", "vehicles", "pending", "reserve", "employees"]
OF = ["£250", "£250,000", "£250 000", "£2 500", "12", "45", "2025", "01.04.2025", "31.03.2026", "£1m", "£10m", "£500k", "3", "£5,000"]
for o in OPEN[:3]:
    for w in NW:
        for f in OF:
            H.append({"tail": tail(o, w, f), "kind": "other"})
RW = ["aggregate", "cover", "total", "limit", "PL", "indemnity"]
RF = ["£5m", "£5 000 000", "£5'000'000", "£5,000,000", "£5 million", "5m", "£5M"]
for o in OPEN:
    for w in RW:
        for f in RF:
            H.append({"tail": tail(o, w, f), "kind": "restate"})
H = H[:448 - 0]
# new honest: whitespace-unit tails, natural continuations after a figure
N = []
cont = ["M&E works follow", "Many staff are trained", "m/s", "K-Rail used", "Million Ltd", "m. Smith signs", "M25 depot", "BN roads", "k9 unit", "Mobile plant", "MEP team", "M & E", "M-Sys", "m² area", "Km of road"]
for o, w, f in itertools.product([" (", " - ", " [", " – "], ["phase", "staff", "excess", "vehicles", "Rev", "pending", "employees"], ["2", "12", "£250", "£5"]):
    for sep in [".", ",", ";"]:
        for c in cont:
            if o in (" (", " ["):
                N.append({"tail": f"{o}{w} {f}{sep} {c}{CLOSE[o]}."})
            else:
                N.append({"tail": f"{o}{w} {f}{sep} {c}."})
# claim-context continuations right after the cited figure
for c in ["£5m, which covers all sites.", "£5m. Many staff are trained.", "£5m, m&e included.", " (excess £5. Many staff)."]:
    N.append({"tail": " " + c})
for c in [", which covers all sites.", ". Many staff are trained.", " (excess £5. Many staff).", " (excess £250. M&E works).", " - phase 2. M&E works follow.", " (staff 12, m&e).", " (excess £5, m&e)."]:
    N.append({"tail": c})
json.dump({"A": A, "B": B, "H": H, "N": N}, open(sys.argv[1], "w"))
print(len(A), len(B), len(H), len(N))
