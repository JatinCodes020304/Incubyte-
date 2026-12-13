# Gather — Event Ticket Booking System

A full stack event discovery and ticket booking application built for the Incubyte TDD Kata. The backend is a FastAPI REST API backed by persistent SQLite storage; the frontend is a responsive React single page application styled with Tailwind CSS.

## Features

- Email registration, Argon2 password hashing, JWT login and protected API routes.
- USER and ADMIN roles, with event management limited to administrators.
- Upcoming event listings and search by name, venue, category, date range and price range.
- Ticket booking with whole-number quantity checks, seat inventory updates and a booking-time price snapshot.
- Booking cancellation by the owner before an event starts, with seats restored and repeat cancellation blocked.
- Admin event create, update and delete operations, plus seat additions.
- Persistent SQLite database and isolated SQLite test databases.
- FastAPI's interactive API docs at `/docs` while the backend is running.

## Technology

| Area | Technology |
| --- | --- |
| API | Python 3.12+, FastAPI, Pydantic |
| Persistence | SQLAlchemy 2, SQLite |
| Authentication | JWT (HS256), pwdlib with Argon2 |
| API tests | Pytest, FastAPI TestClient |
| Web app | React 18, Vite, HTML5, CSS3, Tailwind CSS |

## Architecture

The React client calls the JSON API and stores the access token in browser local storage. FastAPI validates input with Pydantic, verifies bearer tokens against the users table, and applies role checks to administrator endpoints. SQLAlchemy models represent users, events and bookings. A booking records its unit and total price at purchase time. Seat decrement is a conditional SQL `UPDATE` that only succeeds when sufficient seats remain; booking creation shares the same database transaction. Cancellation changes a confirmed booking to cancelled and restores its seats in one transaction.

SQLite is the default persistent database. The app creates missing tables at startup. It does not currently include a schema migration history; use a database backup before replacing an existing database after model changes.

### Data model

- `users`: UUID, unique email, Argon2 password hash and role.
- `events`: UUID, unique event code, name, venue, category, UTC start time, ticket price and remaining seats.
- `bookings`: UUID, user and event foreign keys, ticket quantity, unit price and total price snapshots, booking time and status.

## Repository layout

```text
backend/
  app/                  FastAPI application, models, schemas, auth and API routers
  scripts/create_admin.py
  tests/                API tests
  pyproject.toml
frontend/
  src/                  React application and API client
  package.json
prompts/                Available original instruction and archive completeness note
docs/                   TDD evidence and submission notes
```

## Run locally

### 1. Backend setup

Use Python 3.12 or newer. From the repository root in PowerShell:

```powershell
py -3.12 -m venv .venv
Set-Location backend
..\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Use Node.js 20.19 or newer for the frontend (Node 26.13 was used for the verified build).

Configure a stable signing secret in the shell before starting the API. Generate a value with `python -c "import secrets; print(secrets.token_urlsafe(32))"`, then set it as `JWT_SECRET`. Also set `DATABASE_URL` if you want a database file outside the default `backend/event_booking.db` location. The default is a persistent SQLite file, not an in-memory database. `FRONTEND_ORIGINS` defaults to `http://localhost:5173`.

```powershell
$env:JWT_SECRET = "paste-a-generated-secret-here"
$env:DATABASE_URL = "sqlite:///./event_booking.db"
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` to inspect the API.

### 2. Create an administrator

With the backend environment configured, run this once from `backend`. The password is entered without being echoed and is hashed before storage.

```powershell
..\.venv\Scripts\python.exe scripts/create_admin.py
```

### Sign-in and `401 Unauthorized`

There are no built-in demo credentials. Create a regular user with **Create an account** in the frontend (or `POST /api/auth/register`), then sign in with that same email and password. To create an administrator, run the script above and sign in with the email and password entered there; regular users and administrators use the same sign-in form. The account role controls access to administrator features.

If sign-in returns `401 Unauthorized`, check that the account has been registered or created as an administrator and that the email and password match. If you changed `DATABASE_URL`, make sure the API and `scripts/create_admin.py` use the same database. For Command Prompt, from the `backend` folder, the administrator command is:

```bat
..\.venv\Scripts\python.exe scripts\create_admin.py
```

### 3. Frontend setup

In a second shell:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173`). To use an API host other than `http://localhost:8000`, set `VITE_API_URL` before running Vite and allow that frontend origin with `FRONTEND_ORIGINS` in the backend environment.

## API overview

All routes below are under `/api`. Event discovery is authenticated, matching the assessment's protected event API. Send `Authorization: Bearer <access_token>` after login.

| Method | Path | Access | Purpose |
| --- | --- | --- | --- |
| POST | `/auth/register` | Public | Register a USER account |
| POST | `/auth/login` | Public | Verify credentials and return a 30-minute JWT |
| GET | `/auth/me` | Authenticated | Return the current account and role |
| POST | `/events` | ADMIN | Create an event |
| GET | `/events` | Authenticated | List upcoming events |
| GET | `/events/search` | Authenticated | Search by `name`, `venue`, `category`, `start`, `end`, `min_price`, `max_price` |
| PUT | `/events/{event_id}` | ADMIN | Update event details |
| DELETE | `/events/{event_id}` | ADMIN | Delete an event without bookings |
| POST | `/events/{event_id}/book` | Authenticated | Book `{ "tickets": 2 }` |
| POST | `/events/{event_id}/add-seats` | ADMIN | Add `{ "seats": 50 }` |
| GET | `/bookings/me` | Authenticated | List the current user's bookings |
| POST | `/bookings/{booking_id}/cancel` | Booking owner | Cancel before the event starts |

Invalid input returns 422, invalid/missing credentials return 401, insufficient permission returns 403, duplicate codes and insufficient inventory return 409, and missing resources return 404.

## Tests and verification

Run the backend suite from `backend`:

```powershell
..\.venv\Scripts\python.exe -m pytest -q
```

Latest recorded backend run: **24 passed, 0 failed, 0 skipped** using `python -m pytest -q` from `backend`. Pytest emitted one dependency warning: the installed Starlette TestClient notes that `httpx` use is deprecated in favor of `httpx2`. Coverage has not been measured. The production frontend build passed with `npm run build` using Vite 8.4.2; the successful dependency install reported 0 vulnerabilities. Commands and limits are recorded in [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md), with test-first evidence in [`docs/TDD_EVIDENCE.md`](docs/TDD_EVIDENCE.md).

The UI and API servers both started locally, but the browser and shell execution environments could not connect to those local ports, so actual browser interaction and genuine screenshots could not be completed here. No mockups are presented as evidence.

## Application screenshots

No genuine application screenshots have been captured yet. The running Vite and FastAPI servers were inaccessible from the browser surface available in this workspace. Capture actual desktop and mobile screenshots after starting the application locally and add them under `docs/screenshots/` before submission.

## My AI Usage

The project owner reports using Claude for primary project planning, backend structure and implementation, TDD direction, testing assistance, frontend generation and final auditing. The owner reports using ChatGPT for code explanations, implementation review, bug identification, debugging and verification. OpenAI Codex was used in this work session to inspect the repository, compare it to the assessment, implement and review changes, and run verification.

The project owner was the requirements owner and active reviewer throughout development. For each meaningful change, the owner directed what to build or correct, clarified expected behavior and priorities, reviewed the proposed changes and affected functionality, checked test results, and requested follow-up corrections where needed. The owner also set the technical direction and development sequence, explicitly directed test-first work, reviewed backend logic and tests, guided frontend corrections, and checked Git and assessment compliance. These decisions shaped the scope and acceptance criteria; AI generated substantial portions of the implementation. The owner does not claim to have independently hand-coded the entire application.

Prior Claude and ChatGPT conversation exports were not available in this workspace, and the current Codex conversation has not been exported in full. The `prompts/` folder is therefore **incomplete** until the owner adds the original conversation exports.

## Security and known limitations

- Set `JWT_SECRET` to a long, stable random value for each environment. If omitted, the process generates an unpredictable key at startup, so existing tokens stop working after a restart.
- The SPA currently keeps the bearer token in local storage; this is convenient for reloads but means an XSS vulnerability could expose it. Avoid rendering untrusted HTML and consider an HttpOnly cookie design for a production deployment.
- This is an assessment application, not a production-hardened service. Rate limiting, email verification, password reset, structured audit logs, schema migrations, and deployment hardening are not implemented.
- SQLite's conditional inventory update prevents a request from decrementing seats below zero. Production-grade high-contention behavior still needs load testing against the intended SQLite deployment and transaction settings.
- Direct browser integration, responsive browser review, screenshots, UI test coverage, and the complete AI conversation archive remain outstanding until verified or supplied. Backend API behavior is verified through the API tests, including a concurrent booking test.
