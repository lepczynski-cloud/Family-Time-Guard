"""Family Time Guard 1.3 agent for Windows and Linux."""
from __future__ import annotations

import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import signal
import sys
import threading
import time

from core import GuardStore
from security import ParentAuth
from server import WebContext, start_https_server

if os.name == "nt":
    from windows_control import (
        enable_session_privilege,
        find_child_session,
        lock_session,
        shutdown_computer,
        start_timer,
        terminate_timer_processes,
    )
else:
    from linux_control import (
        enable_session_privilege,
        find_child_session,
        lock_session,
        shutdown_computer,
        start_timer,
        terminate_timer_processes,
    )

VERSION = "1.3.1"
LOG = logging.getLogger("familytimeguard")


def default_data_dir() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData") / "FamilyTimeGuard"
    return Path(os.environ.get("FTG_DATA_DIR", "/var/lib/family-time-guard"))


def asset_path() -> Path:
    return Path(__file__).resolve().parent / "assets"


def configure_log(data_dir: Path) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        data_dir / "agent.log", maxBytes=1_500_000, backupCount=3, encoding="utf-8"
    )
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[handler],
    )


class Monitor:
    """Count active, unlocked child-session time and enforce the daily limit."""

    def __init__(self, store: GuardStore, child_user: str, host_exe: str):
        self.store = store
        self.child_user = child_user
        self.host_exe = host_exe
        self.state_lock = threading.RLock()
        self.info = {
            "label": "Uruchamianie usługi",
            "session_id": None,
            "session_active": False,
            "unlocked": False,
        }
        self.last_loop_at = 0.0
        self.last_timer_heartbeat = 0.0
        self.last_timer_pid = 0
        self.last_timer_restart = 0.0
        self.last_lock_attempt = 0.0
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.warned_unknown_lock = False

    def snapshot(self) -> dict:
        with self.state_lock:
            return dict(self.info)

    def current_child_user(self) -> str:
        with self.state_lock:
            return self.child_user

    def set_child_user(self, username: str) -> None:
        with self.state_lock:
            self.child_user = username
            self.last_timer_heartbeat = 0.0
            self.last_timer_pid = 0
            self.last_timer_restart = 0.0
            self.warned_unknown_lock = False

    def health(self) -> tuple[bool, str]:
        with self.state_lock:
            age = time.monotonic() - self.last_loop_at if self.last_loop_at else 9999
        if age > 10:
            return False, f"monitor stale for {age:.1f}s"
        return True, "ok"

    def timer_ping(self, pid: int = 0) -> None:
        with self.state_lock:
            self.last_timer_heartbeat = time.monotonic()
            if pid > 0:
                self.last_timer_pid = pid

    def start(self) -> None:
        self.thread = threading.Thread(target=self.loop, name="usage-monitor", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=8)

    def _ensure_timer(self, session: dict, now: float) -> None:
        if os.name != "nt" or not self.host_exe:
            return
        with self.state_lock:
            heartbeat_age = (
                now - self.last_timer_heartbeat if self.last_timer_heartbeat else 9999
            )
        if heartbeat_age <= 8 or now - self.last_timer_restart <= 15:
            return
        self.last_timer_restart = now
        killed = terminate_timer_processes(session["session_id"], self.host_exe)
        if killed:
            LOG.warning("Restarting stale timer; terminated %d instance(s)", killed)
            time.sleep(0.5)
        if start_timer(session["session_id"], self.host_exe):
            LOG.info("Timer started in child session %s", session["session_id"])
        else:
            LOG.warning("Could not start timer in child session %s", session["session_id"])

    def loop(self) -> None:
        last_tick = time.monotonic()
        last_day = self.store.today()
        while not self.stop_event.is_set():
            try:
                now = time.monotonic()
                elapsed = now - last_tick
                last_tick = now
                if elapsed < 0 or elapsed > 5:
                    elapsed = 0.0
                day = self.store.today()
                if day != last_day:
                    elapsed = 0.0
                    last_day = day

                child_user = self.current_child_user()
                session = find_child_session(child_user)
                active = session is not None
                unlocked = bool(session and session.get("unlocked") is True)
                if not session:
                    label = "Dziecko niezalogowane"
                    session_id = None
                else:
                    session_id = session.get("session_id")
                    if session.get("locked") is True:
                        label = "Ekran zablokowany"
                    elif session.get("locked") is None:
                        label = "Stan blokady nieznany, czasu nie naliczamy"
                        if not self.warned_unknown_lock:
                            LOG.warning(
                                "The operating system did not expose a reliable lock state; "
                                "usage is paused until it becomes known"
                            )
                            self.warned_unknown_lock = True
                    else:
                        label = "Sesja aktywna"

                self.store.accrue(
                    day,
                    elapsed,
                    session_active=active,
                    session_unlocked=unlocked,
                )
                with self.state_lock:
                    self.info = {
                        "label": label,
                        "session_id": session_id,
                        "session_active": active,
                        "unlocked": unlocked,
                    }
                    self.last_loop_at = now

                if session:
                    self._ensure_timer(session, now)
                    if unlocked and self.store.status(day)["locked_by_policy"]:
                        if now - self.last_lock_attempt > 6:
                            self.last_lock_attempt = now
                            if lock_session(session["session_id"], self.host_exe):
                                LOG.info("Policy lock requested for session %s", session["session_id"])
                            else:
                                LOG.error("Policy lock failed for session %s", session["session_id"])

                self.stop_event.wait(1.0)
            except Exception:
                LOG.exception("Monitor iteration failed")
                with self.state_lock:
                    self.last_loop_at = time.monotonic()
                self.stop_event.wait(3.0)


def agent() -> int:
    data_dir = default_data_dir()
    configure_log(data_dir)
    config_path = data_dir / "config.json"
    if not config_path.exists():
        LOG.error("Missing configuration: %s", config_path)
        return 2
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        child_user = str(config.get("child_username", "")).strip()
        if not child_user:
            raise ValueError("Missing child_username")
        port = int(config.get("port", 8443))
        if not 1024 <= port <= 65535:
            raise ValueError("Invalid port")
        host_exe = str(config.get("host_exe", ""))
    except Exception:
        LOG.exception("Invalid configuration")
        return 2

    auth = ParentAuth(config_path)
    store = GuardStore(data_dir / "history.sqlite3")
    store.log("start_agenta", f"Family Time Guard {VERSION}")
    if not enable_session_privilege():
        LOG.warning("Could not enable session privilege; timer launch may fail")

    monitor = Monitor(store, child_user, host_exe)
    cert_path = data_dir / "https-cert.pem"
    key_path = data_dir / "https-key.pem"
    if not cert_path.exists() or not key_path.exists():
        LOG.error("Missing TLS certificate or key. Run the installer repair option.")
        store.close()
        return 2

    context = WebContext(
        store=store,
        auth=auth,
        monitor=monitor,
        child_user=child_user,
        assets_dir=asset_path(),
        cert_path=cert_path,
        shutdown_callback=shutdown_computer,
        version=VERSION,
    )
    server = start_https_server(context, "0.0.0.0", port, cert_path, key_path)
    stop_requested = threading.Event()

    def request_stop(_signum=None, _frame=None):
        if not stop_requested.is_set():
            stop_requested.set()
            threading.Thread(target=server.shutdown, daemon=True).start()

    for sig in (getattr(signal, "SIGTERM", None), getattr(signal, "SIGINT", None)):
        if sig is not None:
            try:
                signal.signal(sig, request_stop)
            except (ValueError, OSError):
                pass

    try:
        monitor.start()
        LOG.info(
            "HTTPS panel started on port %d; child account=%s; version=%s",
            port,
            child_user,
            VERSION,
        )
        server.serve_forever(poll_interval=0.5)
        return 0
    except Exception:
        LOG.exception("Critical agent failure")
        return 1
    finally:
        monitor.stop()
        server.server_close()
        store.close()


def run() -> int:
    if "--agent" in sys.argv:
        return agent()
    print("Family Time Guard agent. Use --agent.")
    return 2


if __name__ == "__main__":
    raise SystemExit(run())
