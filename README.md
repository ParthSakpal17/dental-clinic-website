🦷 Vikrant Kavitake Dental Clinic Website
A modern, responsive dental clinic website for Vikrant Kavitake Dental Clinic, Ratnagiri, built with HTML5, CSS3, Vanilla JavaScript, Python, and SQLite.
The project provides a premium patient experience with appointment booking, diagnostics visualization, clinic information, and an admin dashboard for appointment management.
________________________________________
✨ Features
Patient Experience
•	Responsive desktop, tablet, and mobile design
•	Sticky navigation bar
•	Mobile hamburger menu
•	Smooth scrolling animations
•	Dark mode support
•	Floating call and WhatsApp buttons
•	Back-to-top button
Clinic Sections
•	Hero section
•	About section
•	Services showcase
•	Diagnostics visualization
•	Statistics counters
•	Testimonials slider
•	Appointment booking form
•	Contact section with Google Maps
Appointment System
•	Appointment request form
•	Form validation
•	Preferred date and time selection
•	WhatsApp and email follow-up options
•	Appointment status management
•	Admin dashboard
Backend Features
•	Python backend
•	SQLite database
•	Appointment storage
•	Admin authentication
•	Optional SMTP email notifications
________________________________________
🛠 Tech Stack
Frontend
•	HTML5
•	CSS3
•	JavaScript (Vanilla)
Backend
•	Python 3
•	SQLite
Libraries
•	GSAP
•	ScrollTrigger
•	Lenis Smooth Scrolling
________________________________________
📁 Project Structure
dental-clinic-website/
│
├── assets/
│   ├── images/
│   └── icons/
│
├── backend/
│   ├── schema.sql
│   └── server.py
│
├── css/
│   └── style.css
│
├── js/
│   ├── script.js
│   └── admin.js
│
├── docs/
│   ├── implementation_plan.md
│   ├── premium_dental_clinic_website_blueprint.md
│   └── project_notes.md
│
├── admin.html
├── index.html
├── README.md
└── .gitignore
________________________________________
🚀 Running Locally
Requirements
•	Python 3 installed
Check installation:
python --version
Start Server
python backend/server.py
or
py backend/server.py
Open Website
http://localhost:8000
Admin Dashboard
http://localhost:8000/admin.html
Default Admin Password
admin123
________________________________________
🗄 Database
SQLite database is created automatically:
backend/smilecare.db
Database schema:
backend/schema.sql
________________________________________
🔐 Production Security
Before deployment:
set ADMIN_KEY=yourStrongPassword
python backend/server.py
Never commit:
•	.env files
•	SQLite databases
•	Patient data exports
•	SMTP credentials
•	Admin passwords
________________________________________
📧 Optional Email Notifications
Configure SMTP environment variables:
set SMTP_HOST=smtp.example.com
set SMTP_PORT=587
set SMTP_USER=your@email.com
set SMTP_PASSWORD=yourPassword
set SMTP_FROM=your@email.com
Start server:
python backend/server.py
________________________________________
📱 WhatsApp Integration
Update clinic WhatsApp number in:
js/script.js
________________________________________
📸 Screenshots
Homepage
Modern hero section with clinic branding and appointment CTA.
Services
Dental treatment cards with responsive layout.
Diagnostics
Interactive oral health visualization section.
Appointment Booking
Patient-friendly booking form with backend integration.
Contact Section
Google Maps, clinic details, WhatsApp and direct call options.
________________________________________
🌟 Future Improvements
•	Patient login portal
•	Online payments
•	Automated reminders
•	Analytics dashboard
•	Multi-clinic support
•	Doctor management system
________________________________________
👨‍💻 Developer
Parth Sakpal
B.Sc Computer Science Student
GitHub: https://github.com/ParthSakpal17
________________________________________
📄 License
This project is intended for educational, portfolio, and demonstration purposes.

## Homepage

![Homepage](screenshots/homepage.png)

## Services

![Services](screenshots/service.png)

## Diagnostics

![Diagnostics](screenshots/diagnostics.png)

## Appointment Booking

![Appointment](screenshots/appointment.png)

## Contact Section

![Contact](screenshots/info.png)

## Location or Address

![Location](screenshots/location.png)