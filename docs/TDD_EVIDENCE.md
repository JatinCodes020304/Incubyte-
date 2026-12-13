# TDD and test evidence

This record distinguishes observed test results from claims about historical development. Dates below follow the assessment workspace date, 2026-12-13.

## Authentication changes

The repository's existing duplicate-registration test was run before changes and failed because a database `IntegrityError` escaped as a server error. I added tests for valid login token issuance and invalid-password rejection, then ran:

```text
python -m pytest tests/test_auth.py -q
3 failed, 1 passed
```

The two new login cases failed because `/api/auth/login` returned 404. After implementing the login route, password verification, JWT signing and duplicate-email conflict handling, the same auth tests passed:

```text
python -m pytest tests/test_auth.py -q
4 passed
```

Further `/auth/me` and password length tests were added and passed in the final backend run. The final count is in the README.

## Event and booking changes

The first event/booking suite was added after initial route code existed; it was used as integration and regression testing, not represented as a test-first cycle. It exposed SQLite's naive datetime round trip and a SQLAlchemy in-memory synchronization comparison bug. Those defects were corrected and the suite passed. A test expectation was also corrected to preserve the remaining seat count in the full event update payload.

No historical Git commits exist in the repository. No earlier TDD cycles or commit evidence are claimed. New TDD cycles should continue to be captured by running and recording the failing test before changing implementation, then recording the passing result after the smallest fix.

## Current test scope and limitations

The final suite passed **24 tests**. It covers registration, duplicate registration, login, invalid passwords, role reporting, invalid and expired tokens, event permissions, event creation/listing/search/update/delete, duplicate event codes, admin seat additions, booking totals and price snapshots, insufficient inventory, integer quantities, booking ownership, cancellation before/after event start, seat restoration, own-bookings privacy, concurrent booking requests against file-backed SQLite, and reopening a persistent SQLite file with foreign-key enforcement. It is not a complete enumeration of the individual audit IDs listed in the master prompt. UI tests, coverage measurement, and browser responsive checks remain outstanding.
