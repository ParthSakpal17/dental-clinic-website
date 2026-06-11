# Vikrant Kavitake Dental Clinic

A modern, responsive dental clinic homepage for Vikrant Kavitake Dental Clinic, Ratnagiri, built with HTML5, CSS3, vanilla JavaScript, and a small Python + SQLite appointment backend.

## Folder Structure

```text
dental-clinic-website/
|-- index.html
|-- css/
|   `-- style.css
|-- js/
|   `-- script.js
|-- assets/
|   |-- images/
|   `-- icons/
`-- README.md
```

## Features

- Sticky responsive navigation with mobile hamburger menu
- Premium hero section with call-to-action buttons
- About, services, doctors, statistics, testimonials, appointment, contact, and footer sections
- Animated counters
- Testimonials slider
- Appointment form validation
- Scroll reveal animations
- Floating call button
- Back-to-top button
- Optional dark mode
- Mobile, tablet, and desktop responsive layout
- Appointment status management in `admin.html`
- WhatsApp and email follow-up links for appointment requests
- Optional SMTP email notifications when environment variables are configured
- Free-tier/self-hosted security architecture with backend-only secrets

## How to Run With Database

This project now has a small Python + SQLite backend for saving appointment requests.

Requirement:

- Install Python 3 if `python --version` does not work in your terminal.

Steps:

1. Open the project folder in VS Code.
2. Open the terminal in this folder.
3. Run one of these commands:

```bash
python backend/server.py
```

If Windows uses the Python launcher:

```bash
py backend/server.py
```

4. Open the website:

```text
http://localhost:8000
```

5. Open the admin dashboard:

```text
http://localhost:8000/admin.html
```

Default admin password:

```text
admin123
```

The SQLite database is created automatically at:

```text
backend/smilecare.db
```

Database table schema is documented in:

```text
backend/schema.sql
```

For production, change the admin password by setting an environment variable before starting the server:

```bash
set ADMIN_KEY=yourStrongPassword
python backend/server.py
```

## Optional Email Notification Setup

The website works without SMTP by saving appointment requests and showing WhatsApp/email follow-up links. To send real email notifications from the backend, set these environment variables before starting the server:

```bash
set SMTP_HOST=smtp.example.com
set SMTP_PORT=587
set SMTP_USER=your@email.com
set SMTP_PASSWORD=yourPassword
set SMTP_FROM=your@email.com
python backend/server.py
```

For WhatsApp, update `CLINIC_WHATSAPP_NUMBER` in `js/script.js` if the clinic has a dedicated WhatsApp mobile number.

## Security Architecture

This project is designed to run without paid services or paid APIs. The default stack is HTML, CSS, JavaScript, Python, and SQLite, so the site can be hosted locally or on a free/self-hosted server.

Core rules:

- Do not place API keys, SMTP passwords, admin keys, analytics tokens, storage credentials, or private URLs in frontend files.
- Frontend code may call only public routes such as `/api/appointments`.
- All secrets must stay in backend environment variables such as `ADMIN_KEY`, `SMTP_HOST`, `SMTP_USER`, and `SMTP_PASSWORD`.
- External integrations must be called from `backend/server.py` or another backend-only module, never directly from browser JavaScript.
- The frontend can store public configuration only, such as clinic phone number, public map links, or public WhatsApp links.
- Keep `.env`, SQLite databases, exported patient data, and server logs out of Git.
- Rotate `ADMIN_KEY` before deployment and avoid the default `admin123` outside local development.

Current backend-only secret examples:

```bash
set ADMIN_KEY=yourStrongPassword
set SMTP_HOST=smtp.example.com
set SMTP_PORT=587
set SMTP_USER=your@email.com
set SMTP_PASSWORD=yourAppPassword
set SMTP_FROM=your@email.com
python backend/server.py
```

## Free Alternatives

Use these options to avoid paid services:

| Need | Free/self-hosted option | Notes |
| --- | --- | --- |
| Email | Gmail SMTP app password, Brevo free SMTP, Mailpit for local testing, or self-hosted SMTP | Configure only on the backend through environment variables. |
| Notifications | WhatsApp click-to-chat links, `mailto:` links, browser email links, or backend-generated email | No paid WhatsApp Business API is required. |
| Analytics | Plausible Community Edition, Umami self-hosted, Matomo self-hosted, or privacy-friendly server logs | Do not add secret analytics tokens to frontend code. |
| File storage | Local `uploads/` folder, SQLite BLOBs for small files, self-hosted MinIO, or free object storage tier | Storage credentials must stay backend-only. |

Recommended production pattern:

```text
Browser frontend
  -> calls public backend endpoint
Python backend
  -> validates request
  -> reads secrets from environment variables
  -> sends email / notification / storage request
SQLite database
  -> stores appointment records locally
```
