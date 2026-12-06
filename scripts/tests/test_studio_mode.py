"""Tests for studio.py's dated pause. Run: python3 -m unittest discover -s scripts/tests"""
import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "studio.py"
spec = importlib.util.spec_from_file_location("studio_mode_under_test", SCRIPT)
studio = importlib.util.module_from_spec(spec)
sys.modules["studio_mode_under_test"] = studio
spec.loader.exec_module(studio)

UNTIL = "2026-12-10T00:00:00Z"


def paused(until=UNTIL):
    return {**studio.DEFAULT_MODE, "mode": "paused", "paused_until": until}


class DatedPause(unittest.TestCase):
    def test_stays_paused_before_the_end(self):
        now = datetime(2026, 12, 9, 23, 59, tzinfo=timezone.utc)
        state, notes = studio.evaluate(paused(), now, [])
        self.assertEqual(state["mode"], "paused")
        self.assertEqual(notes, [])
        self.assertIn("PAUSED until 2026-12-10T00:00:00Z", studio.describe(state))

    def test_resumes_normal_at_the_end(self):
        now = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
        state, notes = studio.evaluate(paused(), now, [])
        self.assertEqual(state["mode"], "normal")
        self.assertIsNone(state["paused_until"])
        self.assertTrue(any("back to NORMAL" in n for n in notes))

    def test_undated_pause_never_ends_by_itself(self):
        now = datetime(2030, 1, 1, tzinfo=timezone.utc)
        state, notes = studio.evaluate(paused(until=None), now, [])
        self.assertEqual(state["mode"], "paused")
        self.assertIn("until Vishal sends 'resume'", studio.describe(state))

    def test_old_mode_files_without_the_field_still_load(self):
        self.assertIn("paused_until", studio.DEFAULT_MODE)


if __name__ == "__main__":
    unittest.main()
