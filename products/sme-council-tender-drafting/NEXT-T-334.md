# NEXT T-334
Done: width cap + tests (see T-334-build.md).
Left:
1. Full backend suite on the exact tree (`python -m pytest -q -n 4 -o addopts="" -p no:cacheprovider` in app/backend); only `-k claimcheck` and the new file were run.
2. Reviewer and security gates.
3. Differential on the attack grids T-293e / T-293d / T-317c against main: expect 0 flips (only quotes with a row of more than 64 cells change, to blocked).
