# Validation report

## Current Windows demo

The updated Windows environment starts the FastAPI app with Chroma and SQLite. The latest workflow suite passed 13 tests with two PostgreSQL-only checks skipped. Three frontend rendering tests and the production build passed. The earlier PostgreSQL run below predates migrations 0004–0006.

The local API exercise covered a confirmed chat request, Engineering manager approval, IT allocation of NX-0001, an employee notification, all seven onboarding steps, policy citation and missing-policy handling. The employee received HTTP 403 for both people administration and analytics. The demo services ran using HTTPX ASGI transport. Browser acceptance testing and Docker execution remain open.

## Earlier backend tests

`python -m unittest discover -s tests -v` passed all 12 tests with PostgreSQL integration enabled. Coverage includes employee access controls, registration role restrictions, assistant authorization and ticket scoping, probe thresholds and staleness, one incident across concurrent failed probes, grouped reports from two employees, and recovery verified by a stored successful probe. It also covers the payment grace period, repeated reconciliation, changed evidence, and concurrent retries that preserve a single payment and verification result.

## PostgreSQL migrations

Applied all three Alembic revisions to a fresh database and separately over the legacy schema on a disposable Windows PostgreSQL 19.0 server. `alembic check` reported no new upgrade operations after the legacy upgrade. Offline PostgreSQL migration SQL also generated successfully. The Compose configuration uses PostgreSQL 16, which was unavailable on this host.

## Demo seed

Ran the existing three-account seed before and after the legacy upgrade. Confirmed that user IDs, email addresses and role values were unchanged and the second run produced no duplicates. Fixed the existing seed output for Windows consoles using code page 1252. The larger Nexora organization seed remains planned.

## Frontend tests

`npm test` passed three rendering checks covering employee navigation, IT support navigation and loading states.

## Frontend build

`npm run build` passed. Vite reported an oversized JavaScript chunk, an older Browserslist dataset and module configuration deprecation warnings.

## Docker Compose validation

Parsed the YAML and checked that all five demo services have no published ports and attach to an internal network. Docker was unavailable, so `docker compose config`, image builds and container startup remain unverified.

## End-to-end workflows

The PostgreSQL tests use a mock transport for service health responses and exercise persisted workflow state. The native Windows full-app smoke was blocked when `chroma-hnswlib` required Microsoft Visual C++ build tools. Docker and the live Groq path were unavailable for this run. Browser-to-Compose acceptance testing remains open. See [demo guide](DEMO_GUIDE.md) for the test steps.
