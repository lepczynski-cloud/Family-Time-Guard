import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "app"))
from security import ParentAuth, password_hash, verify_password


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.config = Path(self.temp.name) / "config.json"
        self.config.write_text(json.dumps({
            "child_username": "child",
            "port": 8443,
            "admin_password": password_hash("admin")
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_simple_password_is_allowed(self):
        hashed = password_hash("a")
        self.assertTrue(verify_password("a", hashed))
        self.assertFalse(verify_password("b", hashed))

    def test_old_configuration_migrates_login_to_admin(self):
        auth = ParentAuth(self.config)
        self.assertEqual(auth.username, "admin")
        self.assertIsNotNone(auth.login("admin", "admin", "127.0.0.1"))

    def test_username_is_checked(self):
        auth = ParentAuth(self.config)
        self.assertIsNone(auth.login("wrong", "admin", "127.0.0.1"))

    def test_change_credentials_accepts_simple_password(self):
        auth = ParentAuth(self.config)
        auth.change_credentials("parent", "1234")
        self.assertEqual(auth.username, "parent")
        self.assertIsNotNone(auth.login("parent", "1234", "127.0.0.1"))

    def test_change_child_username_updates_config(self):
        auth = ParentAuth(self.config)
        auth.change_child_username("kid")
        self.assertEqual(auth.child_username, "kid")
        saved = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(saved["child_username"], "kid")

    def test_five_bad_attempts_block_address(self):
        auth = ParentAuth(self.config)
        for _ in range(5):
            self.assertIsNone(auth.login("admin", "bad", "10.0.0.2"))
        self.assertGreater(auth.blocked_for("10.0.0.2"), 0)


if __name__ == "__main__":
    unittest.main()
