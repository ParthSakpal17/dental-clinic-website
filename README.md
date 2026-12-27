# Vikrant Kavitake Dental Clinic — Website + Booking System

A static frontend (`public/`) backed by a small Python API server (`backend/server.py`)
that stores appointment bookings in SQLite and provides a session-authenticated
admin dashboard.

## Project structure

```
vk-dental-clinic/
├── backend/
│   ├── server.py         # API + static file server (Python 3, stdlib only)
│   ├── schema.sql         # Reference schema (created automatically on first run)
│   ├── .env.example       # Copy to .env and fill in real values
│   ├── smilecare.db        (created automatically — not in git)
│   └── dental_clinic.log   (created automatically — not in git)
├── public/                 # Everything the browser is allowed to see
│   ├── index.html, about.html, services.html, ...
│   ├── css/style.css
│   └── js/main.js, appointment.js, admin.js
├── .gitignore
└── README.md
```

**Why the split matters:** `backend/server.py` only ever serves files from
`public/`. It never serves `backend/` itself. This is intentional and
important — an earlier version of this server pointed its file-serving root
at the whole project folder, which meant the SQLite database (full patient
list) and the server source code were downloadable by anyone who guessed
the URL, no login required. Keep the two folders separate.

## Requirements

- Python 3.9+ (no external packages needed — everything used is in the
  standard library: `http.server`, `sqlite3`, `hashlib`, `secrets`, `smtplib`)

## Running it locally

1. Copy the env template and set a real admin password:
   ```bash
   cp backend/.env.example backend/.env
   # edit backend/.env and set ADMIN_KEY to something strong
   ```

2. Since this server reads environment variables directly (it doesn't parse
   `.env` files itself), export them before starting, for example:
   ```bash
   # macOS/Linux
   export ADMIN_KEY="your-strong-password"
   python3 backend/server.py

   # Windows (cmd)
   set ADMIN_KEY=your-strong-password
   python backend\server.py
   ```
   (If you'd rather have `.env` load automatically, install `python-dotenv`
   and add two lines at the top of `server.py` — intentionally left out
   here to keep the project dependency-free.)

3. Open the site:
   - Public site: http://localhost:8000/
   - Admin dashboard: http://localhost:8000/admin.html (username `admin`,
     password = whatever you set as `ADMIN_KEY`)

4. The SQLite database (`backend/smilecare.db`) and log file are created
   automatically on first run — nothing to set up manually.

## Security features in this build

- Admin password is never stored or compared in plaintext — it's hashed
  with PBKDF2-HMAC-SHA256 (260,000 iterations) at startup.
- Admin sessions are server-side tokens with a 24-hour expiry, not
  long-lived credentials sent on every request.
- CSRF tokens are issued and validated against server-held session state
  (not against another value supplied by the same request — that pattern
  looks like protection but validates nothing).
- Login and public booking endpoints are both rate-limited per IP.
- All appointment fields are validated server-side (name format, exact
  10-digit Indian mobile format, real email format, service whitelist,
  no past dates, no Sundays, booking window capped, notes length capped).
  Client-side validation in `appointment.js` exists only for fast UX —
  the server never trusts it.
- A honeypot field blocks the simplest class of bot spam on the booking form.
- Duplicate-booking guard: the same phone number can't have two pending
  requests on the same date.
- All patient data rendered in the admin dashboard is HTML-escaped before
  being inserted into the page, closing a stored-XSS path that existed in
  an earlier version of the admin table renderer.
- Baseline security headers (CSP, X-Frame-Options, X-Content-Type-Options,
  Referrer-Policy) are set on every response.

## Known limitations (be aware before a real production launch)

- Session and rate-limit state is kept in memory — it resets if the server
  restarts, and this simple approach won't work correctly if you ever run
  more than one server process behind a load balancer. Fine for a single
  small-clinic deployment; would need Redis or a database-backed session
  store to scale further.
- No HTTPS is configured here — this server should sit behind a reverse
  proxy (Nginx, Caddy, or a platform like Render/Railway) that terminates
  TLS. Never expose ADMIN_KEY or patient data over plain HTTP in production.
- Email sending is optional and only activates if all `SMTP_*` variables
  are set; WhatsApp confirmation links work regardless.
- This is a single-admin system — there's no user management, roles, or
  multi-staff accounts.

## Deploying

Any host that can run a long-lived Python process works (a small VPS,
Render, Railway, Fly.io, etc.). Set `ADMIN_KEY` (and optionally the SMTP
variables) as environment variables in your hosting platform's dashboard
rather than committing a `.env` file. Put a reverse proxy in front for
HTTPS, and back up `backend/smilecare.db` regularly since it holds patient
data.
