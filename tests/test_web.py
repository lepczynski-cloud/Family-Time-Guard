import http.client
import json
import re
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode
import sys

APP = Path(__file__).resolve().parents[1] / "src" / "app"
sys.path.insert(0, str(APP))
from core import GuardStore
from security import ParentAuth, password_hash
from server import WebContext, ReusableThreadingHTTPServer, make_handler


class FakeMonitor:
    def __init__(self):
        self.pings = 0
        self.child_user = "child"

    def snapshot(self):
        return {"label": "Sesja aktywna", "session_id": 1, "unlocked": True}

    def health(self):
        return True, "ok"

    def timer_ping(self, pid=0):
        self.pings += 1

    def set_child_user(self, username):
        self.child_user = username


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.config = root / "config.json"
        self.config.write_text(json.dumps({
            "child_username": "child",
            "admin_username": "admin",
            "port": 8443,
            "admin_password": password_hash("admin")
        }), encoding="utf-8")
        self.store = GuardStore(root / "history.sqlite3")
        self.auth = ParentAuth(self.config)
        self.monitor = FakeMonitor()
        cert = root / "cert.pem"
        key = root / "key.pem"
        subprocess.run([
            "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(key), "-out", str(cert), "-days", "1",
            "-subj", "/CN=localhost"
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ctx = WebContext(
            store=self.store,
            auth=self.auth,
            monitor=self.monitor,
            child_user="child",
            assets_dir=APP / "assets",
            cert_path=cert,
            shutdown_callback=lambda: True,
            version="1.3.1-test",
        )
        self.server = ReusableThreadingHTTPServer(("127.0.0.1", 0), make_handler(ctx))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.host, self.port = self.server.server_address

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.store.close()
        self.temp.cleanup()

    def request(self, method, path, fields=None, headers=None):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=3)
        body = None
        request_headers = dict(headers or {})
        if fields is not None:
            body = urlencode(fields)
            request_headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        data = response.read()
        headers_out = dict(response.getheaders())
        connection.close()
        return response.status, headers_out, data

    def login(self):
        status, headers, _ = self.request("POST", "/login", {
            "username": "admin", "password": "admin"
        })
        self.assertEqual(status, 303)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        status, _, page = self.request("GET", "/", headers={"Cookie": cookie})
        self.assertEqual(status, 200)
        csrf = re.search(rb'name="csrf" value="([^"]+)"', page).group(1).decode()
        return cookie, csrf

    def test_login_without_origin_is_not_rejected(self):
        cookie, _ = self.login()
        self.assertTrue(cookie.startswith("__Host-ftg="))

    def test_wrong_username_is_rejected(self):
        status, _, body = self.request("POST", "/login", {
            "username": "other", "password": "admin"
        })
        self.assertEqual(status, 401)
        self.assertIn("Nieprawidłowy", body.decode("utf-8"))

    def test_timer_api_is_loopback_only_and_has_no_request_action(self):
        status, _, body = self.request("GET", "/api/timer/status")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["child_user"], "child")
        status, _, _ = self.request("POST", "/api/timer/heartbeat", {"pid": "123"})
        self.assertEqual(status, 200)
        self.assertEqual(self.monitor.pings, 1)
        status, _, _ = self.request("POST", "/api/child/request", {"request": "1"})
        self.assertEqual(status, 403)

    def test_authenticated_add_time(self):
        cookie, csrf = self.login()
        status, _, _ = self.request("POST", "/action", {
            "csrf": csrf, "action": "add", "minutes": "15"
        }, headers={"Cookie": cookie})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.status()["bonus_minutes"], 15)

    def test_admin_can_change_child_account(self):
        cookie, csrf = self.login()
        status, _, _ = self.request("POST", "/action", {
            "csrf": csrf,
            "action": "child_account",
            "child_username": "kid",
            "current_password": "admin",
        }, headers={"Cookie": cookie})
        self.assertEqual(status, 303)
        self.assertEqual(self.auth.child_username, "kid")
        self.assertEqual(self.monitor.child_user, "kid")

    def test_health_endpoint(self):
        status, _, body = self.request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])


if __name__ == "__main__":
    unittest.main()
