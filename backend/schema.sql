-- Reference schema for the appointments table.
-- You do NOT need to run this manually — backend/server.py calls
-- init_database() on startup and creates this table automatically if it
-- doesn't already exist. This file is kept for documentation and for
-- anyone who wants to inspect/import the schema separately.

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
);

CREATE INDEX IF NOT EXISTS idx_appointments_phone_date ON appointments(phone, date);
