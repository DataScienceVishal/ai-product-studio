#!/usr/bin/env bash
# T-293c differential: the same apply_rules inputs on origin/main and on this tree; no model call, no spend.
#   bash products/sme-council-tender-drafting/eval/harness_t293c/run.sh [work dir] [base ref, default origin/main]
# Prints compare.py's table and the flips. Merge bar: 0 INVENTED rows in "m-blk/b-exp"; every '?' (recorded) flip judged by hand.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PROD="$(cd "$HERE/../.." && pwd)"
REPO="$(git -C "$HERE" rev-parse --show-toplevel)"
WORK="${1:-$(mktemp -d)}"
BASE="${2:-origin/main}"
PY="${PY:-/usr/bin/python3}"
mkdir -p "$WORK"
[ -d "$WORK/main" ] || git -C "$REPO" worktree add --detach "$WORK/main" "$BASE" >/dev/null
MAIN_BACKEND="$WORK/main/products/sme-council-tender-drafting/app/backend"
rm -f "$WORK"/rec.jsonl.*
(cd "$PROD/app/backend" && REC_OUT="$WORK/rec.jsonl" PYTHONPATH="$HERE" $PY -m pytest -p recorder -p no:cacheprovider -o addopts="" -q -n 4 \
    tests/test_tender_claimcheck*.py >"$WORK/recorder-pytest.log" 2>&1) || { tail -5 "$WORK/recorder-pytest.log"; echo "claimcheck tests failed while recording" >&2; }
$PY -I "$HERE/gen_cases.py" "$PROD/eval" "$PROD/app/backend" "$WORK/cases.jsonl" "$WORK/rec.jsonl"
$PY -I "$HERE/run_tree.py" "$MAIN_BACKEND" "$WORK/cases.jsonl" "$WORK/main.jsonl" &
$PY -I "$HERE/run_tree.py" "$PROD/app/backend" "$WORK/cases.jsonl" "$WORK/branch.jsonl" &
wait
$PY -I "$HERE/compare.py" "$WORK/cases.jsonl" "$WORK/main.jsonl" "$WORK/branch.jsonl" | tee "$WORK/compare.txt"
echo "work dir: $WORK (remove the main worktree with: git worktree remove $WORK/main)"
