from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from email.message import EmailMessage
import json
import os
import re
import smtplib
import sqlite3
from urllib.parse import urlparse


ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(__file__).resolve().parent / "smilecare.db"
ADMIN_KEY = os.environ.get("ADMIN_KEY", "admin123")
PORT = int(os.environ.get("PORT", "8000"))
STATUS_OPTIONS = {"new", "confirmed", "completed", "cancelled"}


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_database():
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                email TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL DEFAULT '',
                service TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                notify_channel TEXT NOT NULL DEFAULT 'whatsapp',
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        existing_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(appointments)").fetchall()
        }
        migrations = {
            "time": "ALTER TABLE appointments ADD COLUMN time TEXT NOT NULL DEFAULT ''",
            "notes": "ALTER TABLE appointments ADD COLUMN notes TEXT NOT NULL DEFAULT ''",
            "notify_channel": "ALTER TABLE appointments ADD COLUMN notify_channel TEXT NOT NULL DEFAULT 'whatsapp'",
            "updated_at": "ALTER TABLE appointments ADD COLUMN updated_at TEXT NOT NULL DEFAULT ''",
        }
        for column, statement in migrations.items():
            if column not in existing_columns:
                connection.execute(statement)


def is_valid_appointment(data):
    required_fields = ["name", "phone", "email", "date", "service"]
    if not all(str(data.get(field, "")).strip() for field in required_fields):
        return False

    phone_ok = re.fullmatch(r"[6-9]\d{9}", str(data["phone"]).strip())
    email_ok = re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", str(data["email"]).strip())
    return bool(phone_ok and email_ok)


def build_appointment_message(appointment, status=None):
    current_status = status or appointment.get("status", "new")
    time_text = appointment.get("time") or "Clinic team will confirm the exact time"
    return (
        f"Hello {appointment['name']}, your {appointment['service']} appointment request "
        f"for {appointment['date']} ({time_text}) is marked as {current_status}. "
        "Vikrant Kavitake Dental Clinic, Ratnagiri."
    )


def send_email_notification(appointment, subject, message):
    smtp_host = os.environ.get("SMTP_HOST")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER")
    smtp_password = os.environ.get("SMTP_PASSWORD")
    smtp_from = os.environ.get("SMTP_FROM", smtp_user or "")

    if not all([smtp_host, smtp_user, smtp_password, smtp_from]):
        return {"sent": False, "reason": "SMTP environment variables are not configured."}

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = smtp_from
    email["To"] = appointment["email"]
    email.set_content(message)

    with smtplib.SMTP(smtp_host, smtp_port) as smtp:
        smtp.starttls()
        smtp.login(smtp_user, smtp_password)
        smtp.send_message(email)

    return {"sent": True, "reason": "Email sent."}


class DentalClinicHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/appointments":
            self.handle_get_appointments()
            return

        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/appointments":
            self.handle_create_appointment()
            return
        status_match = re.fullmatch(r"/api/appointments/(\d+)/status", path)
        if status_match:
            self.handle_update_status(int(status_match.group(1)))
            return

        self.send_json({"error": "Not found"}, status=404)

    def do_PATCH(self):
        path = urlparse(self.path).path
        status_match = re.fullmatch(r"/api/appointments/(\d+)/status", path)
        if status_match:
            self.handle_update_status(int(status_match.group(1)))
            return

        self.send_json({"error": "Not found"}, status=404)

    def read_json_body(self):
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length)
        return json.loads(raw_body.decode("utf-8"))

    def send_json(self, payload, status=200):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def handle_create_appointment(self):
        try:
            data = self.read_json_body()
        except json.JSONDecodeError:
            self.send_json({"error": "Invalid JSON body"}, status=400)
            return

        if not is_valid_appointment(data):
            self.send_json({"error": "Invalid appointment data"}, status=400)
            return

        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO appointments (name, phone, email, date, time, service, notes, notify_channel, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    data["name"].strip(),
                    data["phone"].strip(),
                    data["email"].strip(),
                    data["date"].strip(),
                    str(data.get("time", "")).strip(),
                    data["service"].strip(),
                    str(data.get("notes", "")).strip(),
                    str(data.get("notify_channel", "whatsapp")).strip() or "whatsapp",
                ),
            )
            appointment_id = cursor.lastrowid
            appointment = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments
                WHERE id = ?
                """,
                (appointment_id,),
            ).fetchone()

        appointment_dict = {
            "id": appointment[0],
            "name": appointment[1],
            "phone": appointment[2],
            "email": appointment[3],
            "date": appointment[4],
            "time": appointment[5],
            "service": appointment[6],
            "notes": appointment[7],
            "notify_channel": appointment[8],
            "status": appointment[9],
            "created_at": appointment[10],
            "updated_at": appointment[11],
        }
        message = build_appointment_message(appointment_dict)
        email_result = {"sent": False, "reason": "Patient selected WhatsApp or SMTP is not configured."}
        if appointment_dict["notify_channel"] in {"email", "both"}:
            try:
                email_result = send_email_notification(
                    appointment_dict,
                    "Appointment request received",
                    message,
                )
            except Exception as error:
                email_result = {"sent": False, "reason": str(error)}

        self.send_json(
            {
                "message": "Appointment saved successfully",
                "appointment_id": appointment_id,
                "notification": {
                    "email": email_result,
                    "message": message,
                },
            },
            status=201,
        )

    def handle_get_appointments(self):
        if self.headers.get("X-Admin-Key") != ADMIN_KEY:
            self.send_json({"error": "Unauthorized"}, status=401)
            return

        with get_connection() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments
                ORDER BY created_at DESC
                """
            ).fetchall()

        self.send_json({"appointments": [dict(row) for row in rows]})

    def handle_update_status(self, appointment_id):
        if self.headers.get("X-Admin-Key") != ADMIN_KEY:
            self.send_json({"error": "Unauthorized"}, status=401)
            return

        try:
            data = self.read_json_body()
        except json.JSONDecodeError:
            self.send_json({"error": "Invalid JSON body"}, status=400)
            return

        status = str(data.get("status", "")).strip().lower()
        if status not in STATUS_OPTIONS:
            self.send_json({"error": "Invalid status"}, status=400)
            return

        with get_connection() as connection:
            connection.row_factory = sqlite3.Row
            connection.execute(
                """
                UPDATE appointments
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (status, appointment_id),
            )
            row = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments
                WHERE id = ?
                """,
                (appointment_id,),
            ).fetchone()

        if row is None:
            self.send_json({"error": "Appointment not found"}, status=404)
            return

        appointment = dict(row)
        message = build_appointment_message(appointment, status)
        email_result = {"sent": False, "reason": "Email notification was not requested."}
        if data.get("send_email"):
            try:
                email_result = send_email_notification(
                    appointment,
                    f"Appointment {status}",
                    message,
                )
            except Exception as error:
                email_result = {"sent": False, "reason": str(error)}

        self.send_json(
            {
                "appointment": appointment,
                "notification": {
                    "email": email_result,
                    "message": message,
                },
            }
        )


if __name__ == "__main__":
    init_database()
    server = ThreadingHTTPServer(("localhost", PORT), DentalClinicHandler)
    print(f"Vikrant Kavitake Dental Clinic server running at http://localhost:{PORT}")
    print(f"Admin dashboard: http://localhost:{PORT}/admin.html")
    server.serve_forever()
