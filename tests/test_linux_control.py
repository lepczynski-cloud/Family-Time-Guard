import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "app"))
import linux_control


def completed(stdout="", stderr="", code=0):
    return subprocess.CompletedProcess(args=[], returncode=code, stdout=stdout, stderr=stderr)


class LinuxControlTests(unittest.TestCase):
    def test_active_unlocked_child_session_is_detected(self):
        def fake_run(*args, **_kwargs):
            if args[1] == "list-sessions":
                return completed("2 1000 child seat0 tty2\n")
            return completed(
                "Name=child\nActive=yes\nState=active\nLockedHint=no\n"
                "Type=wayland\nClass=user\nRemote=no\n"
            )

        with patch.object(linux_control, "_run", side_effect=fake_run):
            session = linux_control.find_child_session("child")
        self.assertIsNotNone(session)
        self.assertTrue(session["unlocked"])
        self.assertFalse(session["locked"])

    def test_locked_session_is_detected_but_not_unlocked(self):
        def fake_run(*args, **_kwargs):
            if args[1] == "list-sessions":
                return completed("4 1000 child seat0 tty2\n")
            return completed(
                "Name=child\nActive=yes\nState=active\nLockedHint=yes\n"
                "Type=x11\nClass=user\nRemote=no\n"
            )

        with patch.object(linux_control, "_run", side_effect=fake_run):
            session = linux_control.find_child_session("CHILD")
        self.assertTrue(session["locked"])
        self.assertFalse(session["unlocked"])

    def test_unknown_lock_state_fails_safe(self):
        def fake_run(*args, **_kwargs):
            if args[1] == "list-sessions":
                return completed("5 1000 child seat0 tty2\n")
            return completed(
                "Name=child\nActive=yes\nState=active\n"
                "Type=wayland\nClass=user\nRemote=no\n"
            )

        with patch.object(linux_control, "_run", side_effect=fake_run):
            session = linux_control.find_child_session("child")
        self.assertIsNone(session["locked"])
        self.assertFalse(session["unlocked"])

    def test_inactive_session_is_ignored(self):
        def fake_run(*args, **_kwargs):
            if args[1] == "list-sessions":
                return completed("6 1000 child seat0 tty2\n")
            return completed(
                "Name=child\nActive=no\nState=online\nLockedHint=no\n"
                "Type=wayland\nClass=user\nRemote=no\n"
            )

        with patch.object(linux_control, "_run", side_effect=fake_run):
            self.assertIsNone(linux_control.find_child_session("child"))

    def test_lock_session_reports_command_result(self):
        with patch.object(linux_control, "_run", return_value=completed()):
            self.assertTrue(linux_control.lock_session("2"))
        with patch.object(
            linux_control, "_run", return_value=completed(stderr="denied", code=1)
        ):
            self.assertFalse(linux_control.lock_session("2"))


if __name__ == "__main__":
    unittest.main()
