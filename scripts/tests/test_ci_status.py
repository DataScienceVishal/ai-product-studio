"""ci_status.latest_results: newest completed, non-cancelled run per workflow. Run: python3 -m unittest discover -s scripts/tests"""
import importlib.util
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "ci_status.py"
spec = importlib.util.spec_from_file_location("ci_status_under_test", SCRIPT)
ci = importlib.util.module_from_spec(spec)
sys.modules["ci_status_under_test"] = ci
spec.loader.exec_module(ci)


def run(name, status, conclusion, n):
    return {"name": name, "status": status, "conclusion": conclusion, "id": n}


class LatestResults(unittest.TestCase):
    def test_cancelled_and_running_runs_do_not_hide_the_last_result(self):
        runs = [run("tender", "in_progress", None, 5), run("tender", "completed", "cancelled", 4),
                run("tender", "completed", "failure", 3), run("tender", "completed", "success", 2)]
        self.assertEqual(ci.latest_results(runs)["tender"]["id"], 3)

    def test_each_workflow_keeps_its_own_newest_result(self):
        runs = [run("a", "completed", "success", 9), run("b", "completed", "failure", 8), run("a", "completed", "failure", 7)]
        latest = ci.latest_results(runs)
        self.assertEqual((latest["a"]["conclusion"], latest["b"]["conclusion"]), ("success", "failure"))

    def test_no_completed_result_means_no_row(self):
        self.assertEqual(ci.latest_results([run("x", "completed", "cancelled", 1)]), {})


if __name__ == "__main__":
    unittest.main()
