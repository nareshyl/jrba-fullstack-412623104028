# Aadukalam Sports Arena – Full-Stack Booking Application

A responsive court-booking application built for JRBA Section 2 using Flask, SQLite, HTML, CSS and plain JavaScript.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # optional; export variables in your shell
python app.py
```

Open http://127.0.0.1:5000. The database is created and seeded automatically when it does not exist.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Set to `production` on the hosting service |
| `SECRET_KEY` | `dev-only-secret` | Flask session signing key; must be a unique long random value in production |
| `DATABASE_PATH` | `arena.db` | SQLite database file path |

Do not commit `.env`, database files or production secrets. On Render set `APP_ENV=production` and generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`.

## Seed accounts

| Role | Email | Password |
|---|---|---|
| Staff | nandhini@aadukalam.in | Staff@2026 |
| Customer | arun@example.com | Arun@2026 |
| Customer | divya@example.com | Divya@2026 |
| Customer | farhan@example.com | Farhan@2026 |

These are assessment-only accounts. Change or remove them for any real deployment.

## API endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/api/health` | Public | Health and environment |
| GET | `/api/courts` | Public | Active courts; optional `?sport=Badminton` |
| GET | `/api/courts/<id>` | Public | One active court |
| GET | `/api/courts/<id>/slots?date=YYYY-MM-DD` | Public | 16 hourly availability slots |
| GET | `/api/quote?court_id=1&date=YYYY-MM-DD&start_hour=18&hours=2` | Public | Price quote |
| POST | `/api/auth/register` | Public | Create customer account |
| POST | `/api/auth/login` | Public | Start session |
| POST | `/api/auth/logout` | Public | Clear session |
| GET | `/api/auth/me` | Login | Current user |
| POST | `/api/bookings` | Login | Create booking; amount calculated server-side |
| GET | `/api/bookings/mine` | Login | Current user's bookings |
| POST | `/api/bookings/<id>/cancel` | Owner or staff | Cancel booking |
| GET | `/api/admin/bookings?date=YYYY-MM-DD` | Staff | All bookings for a date |

## Tests

```bash
python -m pytest -v
node --test tests/quote.test.js
```

GitHub Actions runs both suites on every push and pull request.

## Deployment on Render

- Create a Web Service connected to this public GitHub repository.
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Set `APP_ENV=production` and a generated `SECRET_KEY`.
- Set `DATABASE_PATH` only if you want a different writable path.
- Verify `/api/health` returns `{"status":"ok","env":"production"}`.

**Free-hosting note:** a local SQLite file on an ephemeral free instance may be reset after restart/redeploy. The supplied seed data is re-created when the database file is absent. Use persistent storage or a managed database for a real service.

## Git workflow expected by the assessment

Commit the starter pricing files before changing them, then create a separate `Fix:` commit with a test for each of the six quote bugs. This project contains the corrected implementation; if reproducing the assessment's required history, use the original starter versions from the supplied PDF/ZIP as the first commit and apply each fix in its own commit. Do not invent commit history after the fact.

## Before submission

- Rename the GitHub repository to `jrba-fullstack-<RegisterNumber>` and make it public.
- Confirm the latest Actions run is green.
- Add your real live URL to this README.
- Complete the report and AI log using your actual screenshots, prompts and verification steps.
- Share the Google Drive folder as Anyone with the link – Viewer.
- Do not push after the assessment deadline.
