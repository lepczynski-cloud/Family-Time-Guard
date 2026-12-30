import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "app"))
from core import GuardStore


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = GuardStore(Path(self.temp.name) / "history.sqlite3")
        self.day = self.store.today()

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_unlocked_active_session_counts_toward_limit(self):
        self.store.accrue(self.day, 3, session_active=True, session_unlocked=True)
        state = self.store.status(self.day)
        self.assertEqual(state["online_seconds"], 3)
        self.assertEqual(state["usage_seconds"], 3)

    def test_locked_session_does_not_count_usage(self):
        self.store.accrue(self.day, 3, session_active=True, session_unlocked=False)
        state = self.store.status(self.day)
        self.assertEqual(state["online_seconds"], 0)
        self.assertEqual(state["usage_seconds"], 0)

    def test_logged_out_session_counts_nothing(self):
        self.store.accrue(self.day, 3, session_active=False, session_unlocked=False)
        state = self.store.status(self.day)
        self.assertEqual(state["online_seconds"], 0)
        self.assertEqual(state["usage_seconds"], 0)

    def test_long_gap_is_capped(self):
        self.store.accrue(self.day, 999, session_active=True, session_unlocked=True)
        self.assertEqual(self.store.status(self.day)["usage_seconds"], 4)

    def test_limit_bonus_and_manual_lock(self):
        self.store.set_limit(1)
        self.store.add_time(15)
        state = self.store.status(self.day)
        self.assertEqual(state["limit_minutes"], 1)
        self.assertEqual(state["bonus_minutes"], 15)
        self.assertFalse(state["locked_by_policy"])
        self.store.set_manual_lock(True)
        self.assertTrue(self.store.status(self.day)["locked_by_policy"])

    def test_history_uses_session_and_usage_names(self):
        self.store.accrue(self.day, 4, session_active=True, session_unlocked=True)
        row = self.store.history(1)[0]
        self.assertIn("session_minutes", row)
        self.assertIn("usage_minutes", row)


if __name__ == "__main__":
    unittest.main()
