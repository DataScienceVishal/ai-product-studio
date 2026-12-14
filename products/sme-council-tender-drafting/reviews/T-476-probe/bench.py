import sys, time, statistics
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1] + "/tests")
import test_tender_claimcheck_t321 as t
res = {}
for unit in ["up 5 ", "minus 30 ", "staff 3 "]:
    ts = [t._backed(unit, 30_000)[0] for _ in range(5)]
    res[unit] = (round(min(ts), 3), round(statistics.median(ts), 3))
print(sys.argv[1][-40:], res)
