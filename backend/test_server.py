import json
import sys
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib import request, error

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import server as dental_server


class DentalClinicServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = TemporaryDirectory()
        cls.db_path = Path(cls.temp_dir.name) / "smilecare.db"
        dental_server.DB_PATH = cls.db_path
        dental_server.init_database()
        cls.server = dental_server.ThreadingHTTPServer(("127.0.0.1", 8765), dental_server.DentalClinicHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(2)
        try:
            cls.temp_dir.cleanup()
        except PermissionError:
            pass

    def _request(self, path, method="GET", payload=None, headers=None):
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
        req = request.Request(f"http://127.0.0.1:8765{path}", data=data, method=method)
        if headers:
            for key, value in headers.items():
                req.add_header(key, value)
        if payload is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with request.urlopen(req, timeout=5) as response:
                body = response.read().decode("utf-8")
                if response.headers.get_content_type() == "application/json":
                    return response.status, json.loads(body) if body else None
                return response.status, body
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8")
            if exc.headers.get_content_type() == "application/json":
                return exc.code, json.loads(body) if body else None
            return exc.code, body

    def test_static_pages_are_served(self):
        status, body = self._request("/")
        self.assertEqual(status, 200)
        self.assertIn("Book Appointment", body or "")

        status, body = self._request("/admin.html")
        self.assertEqual(status, 200)
        self.assertIn("Appointment Dashboard", body or "")

    def test_appointment_lifecycle(self):
        payload = {
            "name": "Asha",
            "phone": "9876543210",
            "email": "asha@example.com",
            "date": "2099-01-01",
            "time": "10:30",
            "service": "Teeth Cleaning",
            "notes": "Routine visit",
            "notify_channel": "email",
        }
        status, body = self._request("/api/appointments", method="POST", payload=payload)
        self.assertEqual(status, 201)
        self.assertIn("Appointment saved successfully", body.get("message", ""))
        appointment_id = body["appointment_id"]

        status, body = self._request("/api/login", method="POST", payload={"username": "admin", "password": "admin123"})
        self.assertEqual(status, 200)
        session_token = body["session_token"]
        csrf_token = body["csrf_token"]

        status, body = self._request("/api/appointments", headers={"X-Session-Token": session_token})
        self.assertEqual(status, 200)
        self.assertGreaterEqual(len(body["appointments"]), 1)

        status, body = self._request(
            f"/api/appointments/{appointment_id}/status",
            method="PATCH",
            payload={"status": "confirmed", "csrf_token": csrf_token, "stored_csrf_token": csrf_token, "send_email": False},
            headers={"X-Session-Token": session_token},
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["appointment"]["status"], "confirmed")

        status, body = self._request(f"/api/appointments/{appointment_id}", method="DELETE", headers={"X-Session-Token": session_token})
        self.assertEqual(status, 200)
        self.assertIn("deleted", body.get("message", ""))


if __name__ == "__main__":
    unittest.main()
