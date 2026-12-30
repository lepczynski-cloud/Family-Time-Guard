"""Administrator credentials, login throttling and authenticated sessions."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

ITERATIONS = 400_000
MAX_CREDENTIAL_LENGTH = 256


def _validate_password_text(password: str) -> None:
    if not isinstance(password, str) or not 1 <= len(password) <= MAX_CREDENTIAL_LENGTH:
        raise ValueError("Hasło nie może być puste i może mieć maksymalnie 256 znaków.")


def _validate_username_text(username: str) -> str:
    username = str(username).strip()
    if not 1 <= len(username) <= 64:
        raise ValueError("Login nie może być pusty i może mieć maksymalnie 64 znaki.")
    if any(ch in username for ch in "\r\n\x00"):
        raise ValueError("Nieprawidłowy login administratora.")
    return username


def _validate_child_username_text(username: str) -> str:
    username = str(username).strip()
    if not 1 <= len(username) <= 128:
        raise ValueError("Nazwa konta dziecka nie może być pusta i może mieć maksymalnie 128 znaków.")
    if any(ch in username for ch in "\r\n\x00"):
        raise ValueError("Nieprawidłowa nazwa konta dziecka.")
    return username


def password_hash(password: str, iterations: int = ITERATIONS) -> dict:
    _validate_password_text(password)
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return {
        "salt_b64": base64.b64encode(salt).decode("ascii"),
        "hash_b64": base64.b64encode(key).decode("ascii"),
        "iterations": int(iterations),
    }


def verify_password(password: str, settings: dict) -> bool:
    try:
        if not isinstance(password, str) or len(password) > MAX_CREDENTIAL_LENGTH:
            return False
        salt = base64.b64decode(settings["salt_b64"], validate=True)
        expected = base64.b64decode(settings["hash_b64"], validate=True)
        rounds = int(settings["iterations"])
        if len(salt) != 16 or len(expected) != 32 or not 100_000 <= rounds <= 2_000_000:
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, rounds
        )
        return hmac.compare_digest(candidate, expected)
    except (KeyError, ValueError, TypeError, UnicodeError):
        return False


class ParentAuth:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.lock = threading.RLock()
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        # Migration from 1.0-1.2: old configurations contained only a password.
        self.data.setdefault("admin_username", "admin")
        self.sessions: dict[str, tuple[float, str]] = {}
        self.failed: dict[str, list[float]] = {}
        self.blocked: dict[str, float] = {}

    @property
    def username(self) -> str:
        return str(self.data.get("admin_username", "admin"))

    @property
    def child_username(self) -> str:
        return str(self.data.get("child_username", ""))

    def check(self, username: str, password: str) -> bool:
        with self.lock:
            return hmac.compare_digest(
                str(username).casefold(), self.username.casefold()
            ) and verify_password(password, self.data["admin_password"])

    def blocked_for(self, remote_ip: str) -> int:
        with self.lock:
            return max(0, int(self.blocked.get(remote_ip, 0) - time.time()))

    def login(self, username: str, password: str, remote_ip: str) -> tuple[str, str] | None:
        with self.lock:
            now = time.time()
            if self.blocked.get(remote_ip, 0) > now:
                return None
            valid_user = hmac.compare_digest(
                str(username).casefold(), self.username.casefold()
            )
            valid_password = verify_password(password, self.data["admin_password"])
            if not (valid_user and valid_password):
                attempts = [t for t in self.failed.get(remote_ip, []) if now - t < 900]
                attempts.append(now)
                self.failed[remote_ip] = attempts
                if len(attempts) >= 5:
                    self.blocked[remote_ip] = now + 900
                    self.failed[remote_ip] = []
                return None
            self.failed.pop(remote_ip, None)
            self.blocked.pop(remote_ip, None)
            session_id = secrets.token_urlsafe(32)
            csrf = secrets.token_urlsafe(24)
            self.sessions[session_id] = (now + 12 * 3600, csrf)
            return session_id, csrf

    def validate(self, session_id: str) -> str | None:
        if not session_id:
            return None
        with self.lock:
            item = self.sessions.get(session_id)
            if not item:
                return None
            expires, csrf = item
            if expires <= time.time():
                self.sessions.pop(session_id, None)
                return None
            return csrf

    def remove(self, session_id: str) -> None:
        with self.lock:
            self.sessions.pop(session_id, None)

    def change_credentials(self, username: str, password: str | None = None) -> None:
        new_username = _validate_username_text(username)
        new_config = dict(self.data)
        new_config["admin_username"] = new_username
        if password is not None and password != "":
            new_config["admin_password"] = password_hash(password)
        with self.lock:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(new_config, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(tmp, self.path)
            self.data = new_config
            self.sessions.clear()
    def change_child_username(self, username: str) -> str:
        new_username = _validate_child_username_text(username)
        with self.lock:
            new_config = dict(self.data)
            new_config["child_username"] = new_username
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(new_config, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(tmp, self.path)
            self.data = new_config
        return new_username

