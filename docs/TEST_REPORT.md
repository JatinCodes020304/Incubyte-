# Test report

**Run date:** 2026-12-13

**Backend command:** `python -m pytest -q` from `backend`

**Frontend command:** `npm run build` from `frontend`

## Results

| Check | Result |
| --- | --- |
| Backend tests | 24 passed, 0 failed, 0 skipped |
| Python compile check | Passed (`python -m compileall -q app tests scripts`) |
| Frontend production build | Passed (Vite 8.4.2) |
| npm install advisory audit | 0 vulnerabilities reported |
| Coverage | Not measured |
| Browser UI integration | Not verified: local ports could not be reached from the browser/shell verification surface |
| Screenshots | Not captured |

The API suite includes auth validation, permission checks, event CRUD/search, booking validation and price snapshotting, cancellation and seat restoration, per-user booking access, and an eight-request concurrent booking scenario with only three seats. The concurrency case confirmed three successful bookings, five conflict responses, and zero seats remaining.

Pytest emitted one warning from the installed Starlette TestClient package: use of `httpx` is deprecated in favor of `httpx2`. It did not affect the result. The npm dependency report initially identified one moderate and one high issue in the Vite 5/esbuild tree. The project was upgraded to Vite 8.4.2 and `@vitejs/plugin-react` 6.3.1; the subsequent installation reported 0 vulnerabilities.

## Gaps

- No UI automation tests or actual screenshot evidence.
- The browser could not connect to the started local FastAPI and Vite servers in this execution environment. The frontend build is verified, but browser-level frontend/API integration is not.
- No coverage percentage, performance/load report beyond the concurrent request test, or migration test.
- The test set is not the full audit ID matrix from the master prompt.
- The complete original AI conversation exports are not available in the workspace.
