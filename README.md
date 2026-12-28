# Vikrant Kavitake Dental Clinic - Website & Appointment Booking System

**🌐 Live Demo:** [Visit Dental Clinic Website](https://dental-clinic-website-p805.onrender.com/)

**💻 GitHub Repository:** [View Source Code](https://github.com/ParthSakpal17/dental-clinic-website)

**🚀 Hosting:** Render (Free Tier)


A full-stack dental clinic website with a responsive frontend, Python backend, SQLite database, appointment booking system, and secure admin dashboard.

**Repository:** [GitHub Repository](https://github.com/ParthSakpal17/dental-clinic-website)

---

## Project Overview

The Vikrant Kavitake Dental Clinic website is designed to provide patients with an accessible way to explore dental services and submit appointment requests online.

The application uses a static frontend served by a lightweight Python backend. Appointment information is stored in an SQLite database and managed through a session-authenticated admin dashboard.

## Features

- **Responsive Website:** Pages for clinic information, services, gallery, and contact details.
- **Online Appointment Booking:** Patients can submit appointment requests through a booking form.
- **Admin Dashboard:** An authenticated dashboard for managing appointment information.
- **SQLite Database:** Stores appointment records locally.
- **Security:** Password hashing, session-based authentication, CSRF protection, and rate limiting.
- **Input Validation:** Server-side validation for appointment details.
- **Spam Protection:** Honeypot field and duplicate-booking checks.
- **Email Integration:** Optional email functionality through SMTP configuration.
- **WhatsApp Links:** Appointment confirmation links.

## Screenshots

### Homepage
![Homepage](screenshots/homepage.png)

### About the Clinic
![About](screenshots/about.png)

### Services
![Services](screenshots/services.png)

### Appointment Booking
![Appointment Booking](screenshots/appointment.png)

### Admin Dashboard
![Admin Dashboard](screenshots/admin.png)

## Tech Stack

| Area | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python 3 |
| Database | SQLite |
| Server | Python `http.server` |
| Security | PBKDF2-HMAC-SHA256, session authentication, CSRF protection |
| Version Control | Git and GitHub |

**Dependencies:** Python 3.9 or later. No external Python packages are required for the core application.

dental-clinic-website/
|
|-- backend/
|   |-- server.py
|   |-- schema.sql
|   |-- .env.example
|
|-- public/
|   |-- index.html
|   |-- about.html
|   |-- services.html
|   |-- appointment.html
|   |-- admin.html
|   |-- contact.html
|   |-- css/
|   |-- js/
|
|-- screenshots/
|-- docs/
|-- assets/
|-- .env.example
|-- .gitignore
|-- README.md

The backend and public frontend are kept separate. The server is configured to serve files from `public/`, rather than exposing backend files or the SQLite database.

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/ParthSakpal17/dental-clinic-website.git
cd dental-clinic-website
```

### 2. Configure the admin password

Open PowerShell in the project directory and set an admin password for your current terminal session:

```powershell
$env:ADMIN_KEY = "your-strong-unique-password"
```

The `.env.example` files are configuration templates. The server reads environment variables directly and does not automatically load `.env` files.

### 3. Start the server

```powershell
python backend/server.py
```

### 4. Open the application

| Page | Local URL |
|---|---|
| Main Website | http://localhost:8000/ |
| Appointment Booking | http://localhost:8000/appointment.html |
| Admin Dashboard | http://localhost:8000/admin.html |

**Admin login:**
- Username: `admin`
- Password: The value configured in `ADMIN_KEY`

The SQLite database and log file are created automatically when the application starts.

## Security Implementation

Security measures implemented in the application include:

- PBKDF2-HMAC-SHA256 password hashing with 260,000 iterations.
- Server-side session tokens with a 24-hour expiry.
- CSRF token generation and validation.
- IP-based rate limiting for login and booking endpoints.
- Server-side validation of appointment information.
- Duplicate pending appointment checks.
- HTML escaping to reduce stored XSS risks.
- Security headers including CSP and X-Frame-Options.
- Separation of public frontend files and private backend files.

## Current Limitations

This project is a functional development build, not a fully production-hardened healthcare platform.

- Session and rate-limit data are stored in memory and reset when the server restarts.
- HTTPS must be configured through a reverse proxy or hosting platform.
- The application currently supports a single administrator.
- Production deployment requires secure database backups and appropriate protection of patient information.

Do not use real patient data in an unsecured deployment.

## Deployment

The frontend and Python backend have different hosting requirements.

- **Frontend:** Can be hosted on a static hosting platform.
- **Backend:** Requires a platform capable of running a persistent Python process.
- **Database:** Requires persistent storage and regular backups.
- **HTTPS:** Must be enabled before handling real user information.

GitHub Pages can host the static frontend, but it cannot execute the Python backend. A full-stack deployment therefore requires a suitable backend hosting service.

## Learning Outcomes

Through this project, I gained practical experience with:

- Building multi-page websites using HTML, CSS, and JavaScript.
- Connecting a frontend to a Python backend.
- Working with SQLite database operations.
- Implementing appointment submission and admin authentication.
- Understanding common web application security risks.
- Organizing and maintaining a project using Git and GitHub.

---

**Developed by Parth Sakpal**  
B.Sc. Computer Science Student | Aspiring Software Engineer

[GitHub Profile](https://github.com/ParthSakpal17) | [LinkedIn](https://www.linkedin.com/in/parth-sakpal-694125357/)