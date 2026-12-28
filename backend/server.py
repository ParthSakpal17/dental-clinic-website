"""
Vikrant Kavitake Dental Clinic — Backend API + static file server.

Run with:
    ADMIN_KEY=your_strong_password python backend/server.py

Serves the site from ../public (NOT the project root — this is intentional,
see SECURITY NOTES below) and exposes a small JSON API under /api/*.
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from email.message import EmailMessage
from datetime import date, datetime, timedelta
import json
import os
import re
import smtplib
import sqlite3
import secrets
import hashlib
import time
import logging
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# SECURITY NOTE (read this before deploying):
# The HTTP server below only ever serves files from PUBLIC_DIR (./public).
# server.py, schema.sql, the .env file, the SQLite database, and the log
# file all live in ./backend — a folder that is NEVER inside the served
# directory tree. Do not change PUBLIC_DIR to point at the project root or
# at ./backend — doing so would expose the database and source code to
# anyone who requests them by URL.
# ---------------------------------------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
PUBLIC_DIR = PROJECT_ROOT / "public"

DATA_DIR = Path(os.environ.get("DATA_DIR", str(BACKEND_DIR)))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "smilecare.db"
LOG_PATH = BACKEND_DIR / "dental_clinic.log"

ADMIN_KEY_RAW = os.environ.get("ADMIN_KEY")
if not ADMIN_KEY_RAW:
    raise ValueError(
        "ADMIN_KEY environment variable must be set before starting the server. "
        "Example: ADMIN_KEY='a-strong-unique-password' python backend/server.py"
    )

PORT = int(os.environ.get("PORT", "8000"))
STATUS_OPTIONS = {"new", "confirmed", "completed", "cancelled"}
ALLOWED_SERVICES = {
    "Teeth Cleaning", "Root Canal", "Dental Crowns",
    "Tooth Extraction", "Teeth Whitening", "Family Dental Care",
}
ALLOWED_CHANNELS = {"whatsapp", "email", "both"}
BOOKING_WINDOW_DAYS = int(os.environ.get("BOOKING_WINDOW_DAYS", "90"))
CLOSED_WEEKDAYS = {6}  # Monday=0 ... Sunday=6 -> clinic closed Sundays

MAX_LOGIN_ATTEMPTS = int(os.environ.get("MAX_LOGIN_ATTEMPTS", "5"))
LOGIN_LOCKOUT_MINUTES = int(os.environ.get("LOGIN_LOCKOUT_MINUTES", "15"))
SESSION_TIMEOUT_HOURS = int(os.environ.get("SESSION_TIMEOUT_HOURS", "24"))

MAX_BOOKING_ATTEMPTS = int(os.environ.get("MAX_BOOKING_ATTEMPTS", "8"))
BOOKING_WINDOW_MINUTES = int(os.environ.get("BOOKING_WINDOW_MINUTES", "10"))

ALLOWED_ORIGINS = {
    origin.strip()
    for origin in os.environ.get("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
}

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler()],
)
logger = logging.getLogger("dental_clinic")

# In-memory state (resets on restart — acceptable for a single-process
# small-clinic deployment; see README for scaling notes)
login_attempts = {}
booking_attempts = {}
user_sessions = {}


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# ---------------------------------------------------------------------------
# Password hashing — PBKDF2-HMAC-SHA256, 260k iterations (stdlib only,
# no external dependency, meets current OWASP minimum iteration guidance).
# This replaces the previous single-round SHA-256 approach, which is too
# fast to resist offline brute-forcing.
# ---------------------------------------------------------------------------
PBKDF2_ITERATIONS = 260_000


def hash_password(password, salt_hex=None):
    if salt_hex is None:
        salt_hex = secrets.token_hex(16)
    salt = bytes.fromhex(salt_hex)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_hex}${derived.hex()}"


def verify_password(stored_hash, password):
    try:
        algo, iterations, salt_hex, hashed = stored_hash.split("$")
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iterations)
        salt = bytes.fromhex(salt_hex)
        derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return secrets.compare_digest(derived.hex(), hashed)
    except (ValueError, AttributeError):
        return False


# Hash the admin password once at startup. The plaintext env var is never
# stored or compared directly again after this point.
ADMIN_KEY_HASH = hash_password(ADMIN_KEY_RAW)
del ADMIN_KEY_RAW


def log_security_event(event_type, details, client_ip=None, severity="INFO"):
    log_data = {
        "event_type": event_type,
        "details": details,
        "client_ip": client_ip,
        "severity": severity,
        "timestamp": time.time(),
    }
    line = f"SECURITY: {json.dumps(log_data)}"
    if severity == "WARNING":
        logger.warning(line)
    elif severity == "ERROR":
        logger.error(line)
    elif severity == "CRITICAL":
        logger.critical(line)
    else:
        logger.info(line)


def generate_token():
    return secrets.token_urlsafe(32)


# ---------------------------------------------------------------------------
# Rate limiting (shared helper for login + public booking endpoint)
# ---------------------------------------------------------------------------
def is_rate_limited(bucket, client_ip, max_attempts, window_minutes):
    current_time = int(time.time())
    window_seconds = window_minutes * 60
    if client_ip in bucket:
        attempts, first_attempt_time = bucket[client_ip]
        if attempts >= max_attempts:
            if current_time - first_attempt_time < window_seconds:
                return True
            del bucket[client_ip]
    return False


def record_attempt(bucket, client_ip):
    current_time = int(time.time())
    if client_ip not in bucket:
        bucket[client_ip] = [1, current_time]
    else:
        attempts, first_attempt_time = bucket[client_ip]
        bucket[client_ip] = [attempts + 1, first_attempt_time]


def record_successful_login(client_ip):
    if client_ip in login_attempts:
        del login_attempts[client_ip]
    log_security_event("LOGIN_SUCCESS", f"Successful login from IP {client_ip}", client_ip, "INFO")


# ---------------------------------------------------------------------------
# Sessions + CSRF
# Both the session token and the CSRF token are generated server-side and
# stored server-side in `user_sessions`. The client only ever echoes back
# the CSRF token it was issued — it can never supply its own "expected"
# value, which is what makes this an actual CSRF check (the previous
# version compared two attacker-supplied values against each other and
# validated nothing).
# ---------------------------------------------------------------------------
def create_session(user_role="admin"):
    session_token = generate_token()
    csrf_token = generate_token()
    user_sessions[session_token] = {
        "created_at": int(time.time()),
        "role": user_role,
        "csrf_token": csrf_token,
    }
    return session_token, csrf_token


def validate_session(session_token):
    if not session_token or session_token not in user_sessions:
        return None
    session_data = user_sessions[session_token]
    age_hours = (int(time.time()) - session_data["created_at"]) / 3600
    if age_hours > SESSION_TIMEOUT_HOURS:
        del user_sessions[session_token]
        return None
    return session_data


def validate_csrf_token(session_token, submitted_csrf_token):
    session_data = user_sessions.get(session_token)
    if not session_data or not submitted_csrf_token:
        return False
    return secrets.compare_digest(submitted_csrf_token, session_data["csrf_token"])


def cleanup_expired_sessions():
    current_time = int(time.time())
    expired = [
        token for token, data in user_sessions.items()
        if (current_time - data["created_at"]) / 3600 > SESSION_TIMEOUT_HOURS
    ]
    for token in expired:
        del user_sessions[token]
    if expired:
        logger.info(f"Cleaned up {len(expired)} expired sessions")


def get_client_ip(handler):
    return handler.client_address[0]


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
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
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_appointments_phone_date ON appointments(phone, date)"
        )


# ---------------------------------------------------------------------------
# Validation
# NAME_RE / field length limits close the "unbounded input" gap. Date
# validation closes the "past dates / Sundays / far future" gap. All of
# this happens server-side because client-side HTML attributes (maxlength,
# min, pattern) can always be bypassed via DevTools or a raw HTTP request —
# the client-side copy of these same rules in appointment.js exists purely
# for a fast, friendly UX, not as the actual security boundary.
# ---------------------------------------------------------------------------
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,79}$")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[^@\s]{2,24}$")


def validate_appointment(data):
    """Returns (is_valid, error_message)."""
    name = str(data.get("name", "")).strip()
    phone = re.sub(r"\D", "", str(data.get("phone", "")))
    email = str(data.get("email", "")).strip()
    date_str = str(data.get("date", "")).strip()
    time_str = str(data.get("time", "")).strip()
    service = str(data.get("service", "")).strip()
    notes = str(data.get("notes", "")).strip()
    notify_channel = str(data.get("notify_channel", "whatsapp")).strip() or "whatsapp"

    if not NAME_RE.match(name):
        return False, "Enter a valid name (letters only, 2-80 characters)."
    if len(email) > 254 or not EMAIL_RE.match(email):
        return False, "Enter a valid email address."
    if not PHONE_RE.match(phone):
        return False, "Enter a valid 10-digit mobile number starting with 6-9."
    if service not in ALLOWED_SERVICES:
        return False, "Select a valid service from the list."
    if notify_channel not in ALLOWED_CHANNELS:
        return False, "Invalid notification channel."
    if len(notes) > 500:
        return False, "Notes must be 500 characters or fewer."
    if time_str and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", time_str):
        return False, "Invalid time format."

    try:
        appt_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return False, "Enter a valid date (YYYY-MM-DD)."

    today = date.today()
    if appt_date < today:
        return False, "Appointment date cannot be in the past."
    if (appt_date - today).days > BOOKING_WINDOW_DAYS:
        return False, f"Appointments can only be booked up to {BOOKING_WINDOW_DAYS} days ahead."
    if appt_date.weekday() in CLOSED_WEEKDAYS:
        return False, "The clinic is closed on Sundays. Please choose another date."

    cleaned = {
        "name": name, "phone": phone, "email": email, "date": date_str,
        "time": time_str, "service": service, "notes": notes,
        "notify_channel": notify_channel,
    }
    return True, cleaned


def build_appointment_message(appointment, status=None):
    current_status = status or appointment.get("status", "new")
    time_text = appointment.get("time") or "our team will confirm the exact time"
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
        return {"sent": False, "reason": "SMTP is not configured."}

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = smtp_from
    email["To"] = appointment["email"]
    email.set_content(message)

    with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as smtp:
        smtp.starttls()
        smtp.login(smtp_user, smtp_password)
        smtp.send_message(email)

    return {"sent": True, "reason": "Email sent."}


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
class DentalClinicHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Serves ONLY from PUBLIC_DIR — see the SECURITY NOTE at the top
        # of this file for why this must never point at PROJECT_ROOT.
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def log_message(self, format, *args):
        logger.info("%s - %s" % (self.client_address[0], format % args))

    def end_headers(self):
        origin = self.headers.get("Origin")
        if origin and origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Session-Token")
        # Baseline security headers for every response
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; "
            "img-src 'self' https://images.unsplash.com data:; "
            "connect-src 'self'; "
            "frame-src https://www.google.com; "
            "frame-ancestors 'none'",
        )
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/appointments":
            self.handle_get_appointments()
            return
        # Block any attempt to reach dotfiles or path traversal remnants
        if any(part.startswith(".") for part in Path(path).parts):
            self.send_json({"error": "Not found"}, status=404)
            return
        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/appointments":
            self.handle_create_appointment()
            return
        if path == "/api/login":
            self.handle_login()
            return
        if path == "/api/logout":
            self.handle_logout()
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
        if content_length > 64 * 1024:  # 64KB is generous for this form
            log_security_event("REQUEST_TOO_LARGE", "Oversized request body", get_client_ip(self), "WARNING")
            raise ValueError("Request body too large")
        raw_body = self.rfile.read(content_length)
        return json.loads(raw_body.decode("utf-8"))

    def send_json(self, payload, status=200):
        response = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)

    def require_session(self):
        session_token = self.headers.get("X-Session-Token")
        session = validate_session(session_token)
        if not session:
            self.send_json({"error": "Unauthorized"}, status=401)
            return None, None
        return session_token, session

    # ------------------------------------------------------------------
    # Public: create appointment
    # ------------------------------------------------------------------
    def handle_create_appointment(self):
        client_ip = get_client_ip(self)

        if is_rate_limited(booking_attempts, client_ip, MAX_BOOKING_ATTEMPTS, BOOKING_WINDOW_MINUTES):
            log_security_event("BOOKING_RATE_LIMITED", "Too many booking attempts", client_ip, "WARNING")
            self.send_json({"error": "Too many requests. Please try again in a few minutes."}, status=429)
            return

        try:
            data = self.read_json_body()
        except (json.JSONDecodeError, ValueError):
            self.send_json({"error": "Invalid request body."}, status=400)
            return

        # Honeypot: a hidden field real users never fill in. Bots that
        # auto-fill every field will trip this and get a fake success
        # response, so they don't learn to adapt.
        if str(data.get("website", "")).strip():
            log_security_event("HONEYPOT_TRIGGERED", "Bot submission blocked", client_ip, "INFO")
            self.send_json({"message": "Appointment saved successfully", "appointment_id": 0}, status=201)
            return

        record_attempt(booking_attempts, client_ip)

        is_valid, result = validate_appointment(data)
        if not is_valid:
            self.send_json({"error": result}, status=400)
            return
        cleaned = result

        with get_connection() as connection:
            existing = connection.execute(
                """
                SELECT id FROM appointments
                WHERE phone = ? AND date = ? AND status IN ('new', 'confirmed')
                """,
                (cleaned["phone"], cleaned["date"]),
            ).fetchone()
            if existing:
                self.send_json(
                    {"error": "You already have a pending appointment on this date."},
                    status=409,
                )
                return

            cursor = connection.execute(
                """
                INSERT INTO appointments (name, phone, email, date, time, service, notes, notify_channel, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    cleaned["name"], cleaned["phone"], cleaned["email"], cleaned["date"],
                    cleaned["time"], cleaned["service"], cleaned["notes"], cleaned["notify_channel"],
                ),
            )
            appointment_id = cursor.lastrowid
            row = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments WHERE id = ?
                """,
                (appointment_id,),
            ).fetchone()

        appointment_dict = dict(zip(
            ["id", "name", "phone", "email", "date", "time", "service", "notes",
             "notify_channel", "status", "created_at", "updated_at"],
            row,
        ))
        message = build_appointment_message(appointment_dict)
        email_result = {"sent": False, "reason": "Patient selected WhatsApp or SMTP is not configured."}
        if appointment_dict["notify_channel"] in {"email", "both"}:
            try:
                email_result = send_email_notification(appointment_dict, "Appointment request received", message)
            except Exception as error:
                logger.error(f"Email send failed: {error}")
                email_result = {"sent": False, "reason": "Email could not be sent."}

        log_security_event("APPOINTMENT_CREATED", f"Appointment {appointment_id} created", client_ip, "INFO")
        self.send_json(
            {
                "message": "Appointment saved successfully",
                "appointment_id": appointment_id,
                "notification": {"email": email_result, "message": message},
            },
            status=201,
        )

    # ------------------------------------------------------------------
    # Admin: list appointments
    # ------------------------------------------------------------------
    def handle_get_appointments(self):
        session_token, session = self.require_session()
        if not session:
            return

        with get_connection() as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments ORDER BY created_at DESC
                """
            ).fetchall()

        self.send_json({"appointments": [dict(row) for row in rows]})

    # ------------------------------------------------------------------
    # Admin: update appointment status
    # ------------------------------------------------------------------
    def handle_update_status(self, appointment_id):
        session_token, session = self.require_session()
        if not session:
            return

        try:
            data = self.read_json_body()
        except (json.JSONDecodeError, ValueError):
            self.send_json({"error": "Invalid request body."}, status=400)
            return

        if not validate_csrf_token(session_token, data.get("csrf_token")):
            log_security_event(
                "CSRF_VALIDATION_FAILED", f"Status update for appointment {appointment_id}",
                get_client_ip(self), "WARNING",
            )
            self.send_json({"error": "CSRF validation failed."}, status=403)
            return

        status = str(data.get("status", "")).strip().lower()
        if status not in STATUS_OPTIONS:
            self.send_json({"error": "Invalid status."}, status=400)
            return

        with get_connection() as connection:
            connection.row_factory = sqlite3.Row
            connection.execute(
                "UPDATE appointments SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, appointment_id),
            )
            row = connection.execute(
                """
                SELECT id, name, phone, email, date, time, service, notes, notify_channel, status, created_at, updated_at
                FROM appointments WHERE id = ?
                """,
                (appointment_id,),
            ).fetchone()

        if row is None:
            self.send_json({"error": "Appointment not found."}, status=404)
            return

        appointment = dict(row)
        log_security_event(
            "APPOINTMENT_STATUS_UPDATE", f"Appointment {appointment_id} -> {status}",
            get_client_ip(self), "INFO",
        )

        message = build_appointment_message(appointment, status)
        email_result = {"sent": False, "reason": "Email notification was not requested."}
        if data.get("send_email"):
            try:
                email_result = send_email_notification(appointment, f"Appointment {status}", message)
            except Exception as error:
                logger.error(f"Email send failed: {error}")
                email_result = {"sent": False, "reason": "Email could not be sent."}

        self.send_json({"appointment": appointment, "notification": {"email": email_result, "message": message}})

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------
    def handle_login(self):
        client_ip = get_client_ip(self)

        if is_rate_limited(login_attempts, client_ip, MAX_LOGIN_ATTEMPTS, LOGIN_LOCKOUT_MINUTES):
            log_security_event("LOGIN_RATE_LIMITED", "Rate limited login attempt", client_ip, "WARNING")
            self.send_json({"error": "Too many login attempts. Please try again later."}, status=429)
            return

        try:
            data = self.read_json_body()
        except (json.JSONDecodeError, ValueError):
            self.send_json({"error": "Invalid request body."}, status=400)
            return

        username = str(data.get("username", "")).strip()
        password = str(data.get("password", "")).strip()

        # Always run both checks through the same code path so a wrong
        # username and a wrong password take an identical amount of time
        # and return an identical error — this avoids leaking which part
        # was wrong (username enumeration).
        username_ok = secrets.compare_digest(username, "admin")
        password_ok = verify_password(ADMIN_KEY_HASH, password) if password else False

        if not (username_ok and password_ok):
            log_security_event("LOGIN_FAILED", "Invalid credentials", client_ip, "WARNING")
            record_attempt(login_attempts, client_ip)
            self.send_json({"error": "Invalid credentials."}, status=401)
            return

        record_successful_login(client_ip)
        session_token, csrf_token = create_session("admin")
        self.send_json({
            "message": "Login successful",
            "session_token": session_token,
            "csrf_token": csrf_token,
            "expires_in_hours": SESSION_TIMEOUT_HOURS,
        })

    def handle_logout(self):
        session_token = self.headers.get("X-Session-Token")
        if session_token in user_sessions:
            del user_sessions[session_token]
        self.send_json({"message": "Logged out successfully"})


if __name__ == "__main__":
    if not PUBLIC_DIR.exists():
        raise RuntimeError(f"Public directory not found at {PUBLIC_DIR}. Create it before starting the server.")
    init_database()
    cleanup_expired_sessions()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), DentalClinicHandler)
    print(f"Vikrant Kavitake Dental Clinic server running at http://localhost:{PORT}")
    print(f"Admin dashboard: http://localhost:{PORT}/admin.html")
    print(f"Serving static files from: {PUBLIC_DIR}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
