"""SQLite persistence and time-limit rules shared by Windows and Linux."""
from __future__ import annotations

import datetime as dt
import sqlite3
import threading
from pathlib import Path


ALLOWED_SETTINGS = {"limit_minutes", "manual_lock"}


class GuardStore:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.db_path, check_same_thread=False, timeout=15)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=10000")
        with self.lock, self.db:
            self.db.executescript(
                """
                CREATE TABLE IF NOT EXISTS daily (
                    day TEXT PRIMARY KEY,
                    online_seconds REAL NOT NULL DEFAULT 0,
                    usage_seconds REAL NOT NULL DEFAULT 0,
                    bonus_minutes INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    detail TEXT NOT NULL DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_events_timestamp ON events(timestamp);
                """
            )
            self.db.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES('limit_minutes','120')"
            )
            self.db.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES('manual_lock','0')"
            )

    @staticmethod
    def today() -> str:
        return dt.datetime.now().astimezone().date().isoformat()

    def get_setting(self, key: str) -> str:
        with self.lock:
            row = self.db.execute(
                "SELECT value FROM settings WHERE key=?", (key,)
            ).fetchone()
            return row[0] if row else ""

    def set_setting(self, key: str, value: str) -> None:
        if key not in ALLOWED_SETTINGS:
            raise ValueError("Setting not allowed")
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def log(self, kind: str, detail: str = "") -> None:
        with self.lock, self.db:
            now = dt.datetime.now().astimezone()
            self.db.execute(
                "INSERT INTO events(timestamp,event_type,detail) VALUES(?,?,?)",
                (now.isoformat(timespec="seconds"), kind[:80], detail[:400]),
            )
            cutoff = (now - dt.timedelta(days=180)).isoformat()
            self.db.execute("DELETE FROM events WHERE timestamp < ?", (cutoff,))

    def _daily(self, day: str):
        self.db.execute("INSERT OR IGNORE INTO daily(day) VALUES(?)", (day,))
        return self.db.execute(
            "SELECT online_seconds,usage_seconds,bonus_minutes FROM daily WHERE day=?",
            (day,),
        ).fetchone()

    def accrue(
        self,
        day: str,
        elapsed_seconds: float,
        *,
        session_active: bool,
        session_unlocked: bool,
    ) -> None:
        """Count only an active and unlocked child session.

        Locking the screen, signing out, sleep, hibernation and service downtime do
        not consume the daily allowance. Gaps longer than four seconds are capped,
        so time is never backfilled after a pause or clock change.
        """
        elapsed = min(4.0, max(0.0, float(elapsed_seconds)))
        active_usage = elapsed if session_active and session_unlocked else 0.0
        online = active_usage
        usage = active_usage
        with self.lock, self.db:
            self._daily(day)
            self.db.execute(
                "UPDATE daily SET online_seconds=online_seconds+?, "
                "usage_seconds=usage_seconds+? WHERE day=?",
                (online, usage, day),
            )

    def status(self, day: str | None = None) -> dict:
        day = day or self.today()
        with self.lock, self.db:
            online, usage, bonus = self._daily(day)
            limit = int(self.get_setting("limit_minutes"))
            manual = self.get_setting("manual_lock") == "1"
            permitted_seconds = max(0, (limit + int(bonus)) * 60)
            remaining = max(0, permitted_seconds - float(usage))
            limit_reached = float(usage) >= permitted_seconds
            return {
                "day": day,
                "limit_minutes": limit,
                "bonus_minutes": int(bonus),
                "usage_seconds": round(float(usage)),
                "online_seconds": round(float(online)),
                "remaining_seconds": int(remaining),
                "manual_lock": manual,
                "limit_reached": limit_reached,
                "locked_by_policy": manual or limit_reached,
            }

    def set_limit(self, minutes: int) -> None:
        if not 1 <= minutes <= 1440:
            raise ValueError("Limit musi wynosić od 1 do 1440 minut.")
        self.set_setting("limit_minutes", str(minutes))
        self.log("zmiana_limitu", f"{minutes} minut dziennie")

    def add_time(self, minutes: int, day: str | None = None) -> None:
        if not 1 <= minutes <= 720:
            raise ValueError("Jednorazowo można dodać od 1 do 720 minut.")
        day = day or self.today()
        with self.lock, self.db:
            _, _, bonus = self._daily(day)
            if int(bonus) + minutes > 1440:
                raise ValueError("Łączny dodatkowy czas nie może przekroczyć 1440 minut.")
            self.db.execute(
                "UPDATE daily SET bonus_minutes=bonus_minutes+? WHERE day=?",
                (minutes, day),
            )
        self.log("dodatkowy_czas", f"+{minutes} minut na {day}")

    def set_manual_lock(self, enabled: bool) -> None:
        self.set_setting("manual_lock", "1" if enabled else "0")
        self.log("blokada_reczna", "włączona" if enabled else "wyłączona")

    def history(self, days: int = 14) -> list[dict]:
        days = max(1, min(90, int(days)))
        today = dt.date.fromisoformat(self.today())
        first = (today - dt.timedelta(days=days - 1)).isoformat()
        with self.lock:
            rows = dict(
                (row[0], row[1:])
                for row in self.db.execute(
                    "SELECT day,online_seconds,usage_seconds,bonus_minutes "
                    "FROM daily WHERE day >= ?",
                    (first,),
                ).fetchall()
            )
        result = []
        for offset in range(days - 1, -1, -1):
            day = (today - dt.timedelta(days=offset)).isoformat()
            online, usage, bonus = rows.get(day, (0.0, 0.0, 0))
            result.append(
                {
                    "day": day,
                    "session_minutes": round(float(online) / 60),
                    "usage_minutes": round(float(usage) / 60),
                    "bonus_minutes": int(bonus),
                }
            )
        return result

    def export_history(self) -> list[dict]:
        with self.lock:
            rows = self.db.execute(
                "SELECT day,online_seconds,usage_seconds,bonus_minutes "
                "FROM daily ORDER BY day ASC"
            ).fetchall()
        return [
            {
                "day": day,
                "session_minutes": round(float(online) / 60),
                "usage_minutes": round(float(usage) / 60),
                "bonus_minutes": int(bonus),
            }
            for day, online, usage, bonus in rows
        ]

    def events(self, count: int = 25) -> list[dict]:
        with self.lock:
            rows = self.db.execute(
                "SELECT timestamp,event_type,detail FROM events "
                "ORDER BY id DESC LIMIT ?",
                (max(1, min(int(count), 100)),),
            ).fetchall()
        return [
            {"time": row[0], "event": row[1], "detail": row[2]} for row in rows
        ]

    def close(self) -> None:
        with self.lock:
            self.db.close()
