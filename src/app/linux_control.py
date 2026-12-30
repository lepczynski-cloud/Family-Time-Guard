"""Linux session detection and lock helpers using systemd-logind/loginctl."""
from __future__ import annotations

import logging
import os
import pwd
import subprocess

LOG = logging.getLogger(__name__)


def _short_user(username: str) -> str:
    return str(username).rsplit("\\", 1)[-1].casefold().strip()


def _run(*args: str, timeout: int = 5) -> subprocess.CompletedProcess:
    return subprocess.run(
        list(args), capture_output=True, text=True, timeout=timeout, check=False
    )


def _session_ids() -> list[str]:
    result = _run("loginctl", "list-sessions", "--no-legend", "--no-pager")
    if result.returncode:
        LOG.warning("loginctl list-sessions failed: %s", result.stderr.strip())
        return []
    output = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if parts:
            output.append(parts[0])
    return output


def _properties(session_id: str) -> dict[str, str]:
    result = _run(
        "loginctl",
        "show-session",
        session_id,
        "--no-pager",
        "--property=Name",
        "--property=Active",
        "--property=State",
        "--property=LockedHint",
        "--property=Type",
        "--property=Class",
        "--property=Remote",
    )
    if result.returncode:
        return {}
    values: dict[str, str] = {}
    for line in result.stdout.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
    return values


def find_child_session(child_username: str) -> dict | None:
    """Return only an active session. Unknown lock state never counts as usage."""
    wanted = _short_user(child_username)
    for session_id in _session_ids():
        props = _properties(session_id)
        if _short_user(props.get("Name", "")) != wanted:
            continue
        if props.get("Active") != "yes" or props.get("State") != "active":
            continue
        if props.get("Class") not in ("", "user"):
            continue
        # GUI sessions normally expose x11 or wayland. TTY remains supported for
        # lightweight child distributions, but only when logind reports lock state.
        locked_value = props.get("LockedHint")
        if locked_value == "yes":
            locked = True
        elif locked_value == "no":
            locked = False
        else:
            locked = None
        return {
            "session_id": session_id,
            "username": props.get("Name", child_username),
            "locked": locked,
            "unlocked": locked is False,
            "type": props.get("Type", ""),
        }
    return None


def lock_session(session_id: str, _host_exe: str = "") -> bool:
    result = _run("loginctl", "lock-session", str(session_id), timeout=10)
    if result.returncode:
        LOG.error("loginctl lock-session failed: %s", result.stderr.strip())
        return False
    return True


def shutdown_computer() -> bool:
    result = _run(
        "shutdown",
        "-h",
        "+1",
        "Family Time Guard: komputer zostanie wyłączony za około minutę.",
        timeout=10,
    )
    if result.returncode:
        LOG.error("shutdown failed: %s", result.stderr.strip())
        return False
    return True


def enable_session_privilege() -> bool:
    return True


def start_timer(_session_id: str, _host_exe: str) -> bool:
    # Linux desktop startup is handled by /etc/xdg/autostart. The root service
    # continues enforcing limits even if the informational window is killed.
    return False


def terminate_timer_processes(_session_id: str, _host_exe: str) -> int:
    return 0


def lock_current_desktop() -> bool:
    return False


def current_username() -> str:
    try:
        return pwd.getpwuid(os.getuid()).pw_name
    except Exception:
        return os.environ.get("USER", "")
