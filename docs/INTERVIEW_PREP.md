# Interview preparation

These answers describe the current source, not a generic event-booking architecture. Use the source and tests to verify each point before the interview.

## Architecture and persistence

**Q: Walk me through a request from the React app to the database.**

The client helper in `frontend/src/api.js` attaches the bearer token and JSON content type. `backend/app/main.py` mounts the routers and creates missing tables. A route validates its payload through Pydantic schemas, gets a SQLAlchemy session through `get_db`, applies auth dependencies where needed, performs database work and returns a response schema.

**Q: Why SQLite, and is the data persistent?**

The assessment allows SQLite. `backend/app/database.py` defaults to `backend/event_booking.db`, a file path, not `:memory:`. The persistence test disposes and recreates an engine, then confirms the user record remains. A deployment should set an explicit `DATABASE_URL` and back up the file.

**Q: What does `create_all` do, and what does this app not support yet?**

The FastAPI lifespan calls `Base.metadata.create_all`, which creates absent tables. It does not migrate existing table schemas. The project has no Alembic revision history, so schema evolution needs a migration plan before production use.

## Authentication and security

**Q: How are passwords stored?**

`backend/app/routers/auth.py` hashes passwords with `pwdlib.PasswordHash.recommended()`, which selects Argon2. Registration never returns the hash. Login verifies a submitted password against the stored hash.

**Q: What is in a JWT and how is it checked?**

The login route signs `sub`, `role`, `iat` and a 30-minute `exp` using HS256. `backend/app/security.py` decodes only the configured algorithm, handles invalid/expired tokens with 401, and loads the current user from the database. Authorization uses the database role rather than trusting a stale role claim in the token.

**Q: What happens if `JWT_SECRET` is missing?**

The process gets an unpredictable random fallback so a hard-coded development secret is not exposed. That means tokens stop validating when the process restarts. Set a stable high-entropy `JWT_SECRET` in every environment.

**Q: What is the main frontend token risk?**

The client keeps the bearer token in local storage to survive reloads. A successful XSS could read it. This assessment implementation avoids injecting untrusted HTML, but a production design should consider HttpOnly secure cookies and add CSRF protections appropriate to that design.

## Booking correctness

**Q: How does the app avoid selling more seats than exist?**

`backend/app/routers/bookings.py` issues a conditional update: decrement only where the event ID matches, enough seats remain, and the event has not started. It checks the affected-row count before creating the booking. `test_concurrent_bookings_never_oversell` sends eight simultaneous one-ticket requests to an event with three seats; exactly three succeed and inventory ends at zero.

**Q: Why check event availability before the SQL update as well?**

The initial lookup distinguishes a missing event, past event and clearly insufficient inventory so the API can return a useful error. The SQL predicate is the final race-safe guard; the pre-check alone would not prevent two requests from both reading the same seat count.

**Q: What concurrency trade-off remains?**

The conditional update prevents a negative seat count, and SQLite serializes writes. SQLite's write-lock behavior can still limit throughput or return transient lock errors under heavier contention. The test covers a small concurrent case, not load or production traffic. A high-volume service may need retry policy or a database with row-level locking.

**Q: Why store unit and total price on the booking?**

The booking stores `unit_price` and `total_price` when the transaction is made, so a later admin price change does not rewrite the buyer's historical purchase amount. The test changes the event price after booking and checks the saved total remains unchanged.

**Q: How does cancellation avoid restoring seats twice?**

The route checks booking ownership and event start time, then updates the booking only when its status is still `confirmed`. If the update affects no row, it returns 409. The seat increment and status change are committed together so a successful cancellation restores its inventory once.

**Q: Why keep cancelled bookings when deleting events is requested?**

Booking history is useful for audit and user records. The app rejects deletion when any booking references an event and turns on SQLite foreign-key enforcement. A soft-delete/archive field could be a future design if event removal must remain possible without losing history.

## API and quality

**Q: Which role may modify events?**

`admin_user` in `backend/app/security.py` depends on a valid current user and checks for role `ADMIN`. Create, update, delete and add-seat routes depend on it. The tests exercise forbidden mutation attempts by a USER.

**Q: How are user booking records isolated?**

`GET /api/bookings/me` filters by the authenticated user ID. Cancellation separately checks the booking owner before changing it. A test confirms one user cannot see another user's records or cancel another user's booking.

**Q: What was done test-first?**

The duplicate-registration regression was already present and failed in the baseline. New login tests were added and run while `/api/auth/login` still returned 404; after implementing login and the 409 duplicate response, those tests passed. This session records that genuine cycle in `docs/TDD_EVIDENCE.md`. The full earlier development history was unavailable, and the event route tests followed initial implementation, so do not claim every feature was developed using TDD.

**Q: What was your role when AI proposed or made changes?**

Describe yourself as the requirements owner and active reviewer. You set priorities and expected behavior, directed implementation or corrections, reviewed affected functionality, checked test outcomes, and requested follow-up changes when the result did not meet the requirements. Be clear that AI generated substantial implementation code; explain how you reviewed and verified it rather than claiming to have hand-coded all of it.

**Q: What is not yet submission-ready?**

The local backend suite and frontend production build pass. The browser environment could not connect to locally started servers, so browser integration, responsive visual validation and screenshots are outstanding. The AI conversation archive is also incomplete because the original session exports are not available in the workspace.
