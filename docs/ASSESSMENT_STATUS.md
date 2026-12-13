# Assessment status

Status compares the official four-page `TDD Kata: Event Ticket Booking System` PDF with the current repository. The longer pasted master prompt is treated as the owner's work plan and audit checklist, not as the official source document.

| Official requirement | Status | Evidence or remaining gap |
| --- | --- | --- |
| Functional REST API | PARTIAL | FastAPI routes and 24 API tests; direct local browser-to-API integration was blocked by this environment. |
| Registration and login | PASS | Argon2 password hashing, normalized email, JWT login, `/auth/me`; tests cover duplicate, invalid credentials, short password and invalid/expired token. |
| Token-based protected endpoints | PASS | Bearer token validation and persisted user/role lookup; event and booking routes protected. |
| Persistent database; no in-memory-only DB | PASS | File-backed SQLite default; test reopens a database file and checks SQLite foreign-key enforcement. |
| Event list, search, create, update, delete | PASS | Upcoming event list; name, venue, category, date and price filters; admin CRUD. Event deletion is blocked when booking history exists. |
| Booking business rules and persistent records | PASS | Integer quantity, capacity condition, past event rejection, timestamp, status and price snapshot; tested including concurrent booking requests. |
| Cancellation ownership, deadline, restoration, no duplicate | PASS | Owner check, start-time check, atomic status update and seat restoration; tested. |
| Admin authorization | PASS | Admin dependency gates mutations; setup utility creates an administrator; regular user mutation attempts return 403. |
| React single-page application | PARTIAL | React/Vite UI implements auth, event discovery/search/date/price filters, bookings and admin controls. Production build passes; browser integration and responsive visual review were blocked. |
| HTML5, CSS3, Tailwind CSS | PASS | Vite HTML entry, responsive CSS and Tailwind utilities/configuration. |
| Meaningful automated tests | PARTIAL | 24 tests cover core cases; no UI suite, complete audit-ID matrix or coverage report. |
| Visible Red-Green-Refactor evidence | PARTIAL | Genuine auth test-first run recorded in `docs/TDD_EVIDENCE.md`; no earlier commit history existed and event tests were added after route code. The full workflow is not demonstrated by historical commits. |
| Clean, maintainable code | PARTIAL | Small routers, Pydantic schemas and separate auth dependencies; no lint/type-check suite and no schema migration history. |
| Meaningful Git commits with AI co-author attribution | PARTIAL | Repository had no commits on inspection. Current implementation commits carry verified Codex attribution, but they cannot show the owner's earlier development sequence or frequent historical commits. |
| Comprehensive README, including `My AI Usage` | PASS | Setup, API, architecture, test report, attribution and limitations documented. |
| Test report | PASS | Actual outcomes, commands, test counts and gaps in `docs/TEST_REPORT.md`. |
| Genuine screenshots | FAIL | None captured. Local application ports were not reachable through the available browser execution surface. |
| Complete AI conversation archive in root `prompts/` | FAIL | Only the supplied master prompt is preserved. Original Claude, prior ChatGPT and full Codex histories/responses are unavailable here; completeness is explicitly marked incomplete. |
| Optional deployment | NOT REQUIRED | The PDF marks deployment as an optional bonus. |

## Submission blockers

1. Add original, complete conversation exports for Claude, ChatGPT and Codex, including assistant responses. Do not fabricate or reconstruct missing sessions.
2. Run the application in a browser outside this isolated environment; verify desktop/mobile layouts, complete the UI-to-API workflow, and capture genuine screenshots.
3. Extend the tests toward the detailed audit case list, add UI automation, and measure coverage if required by the assessment reviewer.
4. Confirm the submission destination and produce the public repository link or verified Git bundle. No remote is configured in this workspace.
