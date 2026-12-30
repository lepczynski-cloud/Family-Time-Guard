"""Local HTTPS dashboard and loopback-only timer API."""
from __future__ import annotations

import csv
import hashlib
import hmac
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import ipaddress
import json
import logging
from pathlib import Path
import ssl
import threading
from urllib.parse import parse_qs, urlsplit

from dashboard import dashboard, fmt_remainder, login_page, minutes, result

LOG = logging.getLogger(__name__)
SESSION_COOKIE = "__Host-ftg"


class WebContext:
    def __init__(
        self,
        *,
        store,
        auth,
        monitor,
        child_user: str,
        assets_dir: Path,
        cert_path: Path,
        shutdown_callback,
        version: str,
    ):
        self.store = store
        self.auth = auth
        self.monitor = monitor
        self.child_user = child_user
        self.assets_dir = assets_dir
        self.shutdown_callback = shutdown_callback
        self.version = version
        der = ssl.PEM_cert_to_DER_cert(cert_path.read_text(encoding="utf-8"))
        self.fingerprint = hashlib.sha256(der).hexdigest().upper()
        self.action_lock = threading.RLock()


def make_handler(ctx: WebContext):
    class Handler(BaseHTTPRequestHandler):
        server_version = f"FamilyTimeGuard/{ctx.version}"
        sys_version = ""

        def log_message(self, fmt, *args):
            LOG.info("http %s - %s", self.client_address[0], fmt % args)

        def _headers(
            self,
            status: int,
            mime: str,
            length: int,
            *,
            cookie: str = "",
            location: str = "",
        ) -> None:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "same-origin")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
            )
            if cookie:
                self.send_header("Set-Cookie", cookie)
            if location:
                self.send_header("Location", location)
            self.end_headers()

        def _send(
            self,
            data: bytes | str,
            mime: str = "text/html; charset=utf-8",
            status: int = 200,
            *,
            cookie: str = "",
            location: str = "",
        ) -> None:
            if isinstance(data, str):
                data = data.encode("utf-8")
            self._headers(status, mime, len(data), cookie=cookie, location=location)
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _json(self, value: dict, status: int = 200) -> None:
            self._send(
                json.dumps(value, ensure_ascii=False).encode("utf-8"),
                "application/json; charset=utf-8",
                status,
            )

        def _redirect(self, location: str, cookie: str = "") -> None:
            self._send(
                b"",
                "text/plain",
                HTTPStatus.SEE_OTHER,
                cookie=cookie,
                location=location,
            )

        def _session_cookie(self) -> str:
            try:
                jar = SimpleCookie()
                jar.load(self.headers.get("Cookie", ""))
                return jar[SESSION_COOKIE].value if SESSION_COOKIE in jar else ""
            except Exception:
                return ""

        def _csrf(self) -> str | None:
            return ctx.auth.validate(self._session_cookie())

        def _is_loopback(self) -> bool:
            try:
                return ipaddress.ip_address(self.client_address[0]).is_loopback
            except ValueError:
                return False

        def _form(self) -> dict[str, str] | None:
            try:
                length = int(self.headers.get("Content-Length", "-1"))
            except ValueError:
                return None
            if length < 0 or length > 16_384:
                return None
            if not self.headers.get("Content-Type", "").startswith(
                "application/x-www-form-urlencoded"
            ):
                return None
            try:
                raw = self.rfile.read(length).decode("utf-8", errors="strict")
                parsed = parse_qs(raw, keep_blank_values=True, max_num_fields=20)
                return {key: values[0] for key, values in parsed.items() if values}
            except (UnicodeDecodeError, ValueError):
                return None

        def _origin_ok(self) -> bool:
            """Validate state-changing authenticated requests when Origin exists.

            Login intentionally does not use this check. Earlier releases rejected
            valid browser logins when Origin was omitted or normalized by the browser.
            """
            origin = self.headers.get("Origin")
            if not origin:
                return True
            try:
                source = urlsplit(origin)
                return (
                    source.scheme == "https"
                    and source.netloc.casefold()
                    == self.headers.get("Host", "").casefold()
                )
            except ValueError:
                return False

        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ("/assets/style.css", "/assets/app.js"):
                name = "style.css" if path.endswith(".css") else "app.js"
                mime = (
                    "text/css; charset=utf-8"
                    if name.endswith(".css")
                    else "text/javascript; charset=utf-8"
                )
                try:
                    self._send((ctx.assets_dir / name).read_bytes(), mime)
                except FileNotFoundError:
                    self._send("Asset unavailable", status=404)
                return

            if path == "/health":
                if not self._is_loopback():
                    self._json({"error": "Forbidden"}, 403)
                    return
                healthy, detail = ctx.monitor.health()
                self._json(
                    {"ok": healthy, "detail": detail, "version": ctx.version},
                    200 if healthy else 503,
                )
                return

            if path == "/api/timer/status":
                if not self._is_loopback():
                    self._json({"error": "Forbidden"}, 403)
                    return
                state = ctx.store.status()
                state.update(
                    {
                        "child_user": ctx.child_user,
                        "session_label": ctx.monitor.snapshot()["label"],
                        "version": ctx.version,
                    }
                )
                self._json(state)
                return

            csrf = self._csrf()
            if path == "/login":
                self._send(login_page(version=ctx.version))
                return
            if not csrf:
                if path.startswith("/api/"):
                    self._json({"error": "Login required"}, 401)
                else:
                    self._redirect("/login")
                return

            if path == "/":
                self._send(
                    dashboard(
                        ctx.store,
                        ctx.monitor.snapshot(),
                        csrf,
                        ctx.fingerprint,
                        ctx.auth.username,
                        ctx.child_user,
                        ctx.version,
                    )
                )
                return
            if path == "/api/admin/status":
                state = ctx.store.status()
                self._json(
                    {
                        **state,
                        "remaining_fmt": fmt_remainder(state["remaining_seconds"]),
                        "usage_fmt": minutes(state["usage_seconds"]),
                        "online_fmt": minutes(state["online_seconds"]),
                        "session_label": ctx.monitor.snapshot()["label"],
                    }
                )
                return
            if path == "/export.csv":
                output = io.StringIO()
                writer = csv.writer(output)
                writer.writerow(
                    [
                        "Data",
                        "Aktywne używanie [min]",
                        "Dodatkowy czas [min]",
                    ]
                )
                for entry in ctx.store.export_history():
                    writer.writerow(
                        [
                            entry["day"],
                            entry["usage_minutes"],
                            entry["bonus_minutes"],
                        ]
                    )
                self._send("\ufeff" + output.getvalue(), "text/csv; charset=utf-8")
                return
            self._send("Nie znaleziono strony.", status=404)

        def do_POST(self):
            path = urlsplit(self.path).path
            form = self._form()
            if form is None:
                self._send("Invalid form", status=400)
                return

            if path == "/api/timer/heartbeat":
                if not self._is_loopback():
                    self._json({"error": "Forbidden"}, 403)
                    return
                try:
                    pid = int(form.get("pid", "0"))
                except ValueError:
                    pid = 0
                ctx.monitor.timer_ping(pid)
                self._json({"ok": True})
                return

            if path == "/login":
                username = form.get("username", "")
                password = form.get("password", "")
                if not (0 < len(username) <= 64 and 0 < len(password) <= 256):
                    self._send(
                        login_page("Nieprawidłowy login lub hasło.", version=ctx.version),
                        status=400,
                    )
                    return
                credentials = ctx.auth.login(
                    username, password, self.client_address[0]
                )
                if not credentials:
                    blocked = ctx.auth.blocked_for(self.client_address[0])
                    message = (
                        "Zbyt wiele prób. Spróbuj za 15 minut."
                        if blocked
                        else "Nieprawidłowy login lub hasło."
                    )
                    self._send(
                        login_page(message, version=ctx.version), status=401
                    )
                    return
                session_id, _csrf = credentials
                ctx.store.log("logowanie_admina", f"{username} z {self.client_address[0]}")
                self._redirect(
                    "/",
                    f"{SESSION_COOKIE}={session_id}; Path=/; Secure; HttpOnly; "
                    "SameSite=Strict; Max-Age=43200",
                )
                return

            csrf_expected = self._csrf()
            if path == "/logout":
                if csrf_expected:
                    ctx.auth.remove(self._session_cookie())
                self._redirect(
                    "/login",
                    f"{SESSION_COOKIE}=; Path=/; Secure; HttpOnly; "
                    "SameSite=Strict; Max-Age=0",
                )
                return

            if path != "/action" or not csrf_expected:
                self._send("Access denied", status=403)
                return
            if not self._origin_ok():
                LOG.warning(
                    "Rejected authenticated POST origin=%r host=%r",
                    self.headers.get("Origin", "")[:120],
                    self.headers.get("Host", "")[:120],
                )
                self._send("Forbidden origin", status=403)
                return
            if not hmac.compare_digest(form.get("csrf", ""), csrf_expected):
                self._send("Invalid CSRF token", status=403)
                return

            try:
                with ctx.action_lock:
                    action = form.get("action", "")
                    if action == "add":
                        value = int(form.get("minutes", "0"))
                        ctx.store.add_time(value)
                        message = f"Dodano {value} minut."
                    elif action == "lock":
                        ctx.store.set_manual_lock(True)
                        message = "Włączono blokadę. Sesja dziecka zostanie zablokowana."
                    elif action == "unlock":
                        ctx.store.set_manual_lock(False)
                        message = "Ręczna blokada została zdjęta."
                    elif action == "limit":
                        value = int(form.get("minutes", "0"))
                        ctx.store.set_limit(value)
                        message = f"Nowy limit: {value} minut dziennie."
                    elif action == "child_account":
                        current_password = form.get("current_password", "")
                        if not ctx.auth.check(ctx.auth.username, current_password):
                            raise ValueError("Nieprawidłowe hasło administratora.")
                        child_username = ctx.auth.change_child_username(
                            form.get("child_username", "")
                        )
                        ctx.child_user = child_username
                        ctx.monitor.set_child_user(child_username)
                        ctx.store.log(
                            "zmiana_konta_dziecka", child_username
                        )
                        message = f"Konto dziecka: {child_username}."
                    elif action == "credentials":
                        current_password = form.get("current_password", "")
                        if not ctx.auth.check(ctx.auth.username, current_password):
                            raise ValueError("Nieprawidłowe obecne hasło.")
                        username = form.get("username", "")
                        new_password = form.get("password", "")
                        confirmation = form.get("confirm_password", "")
                        if new_password != confirmation:
                            raise ValueError("Nowe hasła muszą być identyczne.")
                        ctx.auth.change_credentials(
                            username, new_password if new_password else None
                        )
                        ctx.store.log(
                            "zmiana_danych_logowania", "Wylogowano wszystkie sesje"
                        )
                        self._redirect(
                            "/login",
                            f"{SESSION_COOKIE}=; Path=/; Secure; HttpOnly; "
                            "SameSite=Strict; Max-Age=0",
                        )
                        return
                    elif action == "shutdown":
                        if not ctx.shutdown_callback():
                            raise RuntimeError(
                                "System odrzucił żądanie wyłączenia komputera."
                            )
                        ctx.store.log(
                            "zdalne_wylaczenie", "Zaplanowano wyłączenie komputera"
                        )
                        message = "Zaplanowano wyłączenie komputera."
                    else:
                        raise ValueError("Nieznane działanie.")
                LOG.info("Administrator action: %s", action)
                self._redirect("/")
            except (ValueError, RuntimeError) as exc:
                self._send(
                    result(str(exc), success=False, version=ctx.version), status=400
                )
            except Exception:
                LOG.exception("Administrator action failed")
                self._send(
                    result(
                        "Nie udało się wykonać działania. Sprawdź log usługi.",
                        False,
                        version=ctx.version,
                    ),
                    status=500,
                )

    return Handler


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 32


def start_https_server(
    ctx: WebContext, host: str, port: int, cert_path: Path, key_path: Path
):
    server = ReusableThreadingHTTPServer((host, port), make_handler(ctx))
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.minimum_version = ssl.TLSVersion.TLSv1_2
    ssl_context.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    server.socket = ssl_context.wrap_socket(server.socket, server_side=True)
    return server
