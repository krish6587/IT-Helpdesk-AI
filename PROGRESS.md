# Enterprise implementation progress

The local branch is codex/enterprise-service-desk. The Windows demo runs at http://127.0.0.1:3001 with a SQLite database and in-process demo services. Docker Compose retains the PostgreSQL and private network configuration.

## Working flows

- Service Health records probes against five simulated applications. Three failures open one incident, employee reports are grouped, and successful probes verify recovery.
- Business Operations detects synthetic payment-order mismatches after a grace period. Approval and execution are independent steps with recorded verification.
- The assistant supports scoped ticket, asset, request, health and recovery lookups. Laptop requests require explicit confirmation. A stock check precedes submission and a conditional update prevents double allocation.
- Twelve catalogue entries are available through Service Requests and Onboarding. Managers review departmental requests. IT staff fulfill approved requests. Assets, notifications and request audit history show the recorded changes.
- Employee onboarding and offboarding use ordered checklists with team-specific completion, evidence and progress. Account setup and new hire equipment steps are manually evidenced demo tasks.
- Policy questions can return a passage and uploaded filename. A missing travel reimbursement policy returned an uncertainty message. The broader troubleshooting pipeline still uses Chroma and LangGraph.
- Admin Overview supports editing SLA targets. A background scan tracks first staff responses, emits deduplicated warnings and flags breached tickets. Users can rate resolved tickets and reopen them. People & Roles allows administrative role and department changes.

## Files and database

Existing application routes, authentication, ticket handling, chat, navigation, startup and Docker configuration were updated. New modules include backend/services, backend/db/operations.py, backend/db/workflows.py, backend/routers/operations.py, backend/routers/business.py, backend/routers/workflows.py, backend/seed_workflows.py and the OperationsPage, BusinessOperationsPage and Workflows React pages. Tests are under backend/tests and frontend/tests.

Alembic revisions 0001 through 0003 add monitoring, incident, assistant and recovery records. Revision 0004 corrects SQLite active incident uniqueness. Revision 0005 adds membership, assets, requests, tasks and events. Revision 0006 adds SLA settings, alerts and resolution feedback. The legacy tables retain their existing initialization path.

## Verification

The local API returned completed laptop allocation and onboarding records. The inventory contains 150 physical assets and 40 software licences. User access to administration and analytics returned HTTP 403. All five local probes returned Operational. See TEST_REPORT.md for test coverage.

## Remaining work and sequence

1. Add configurable approval rules, attachments, full asset lifecycle history, automated onboarding allocations and overdue reminders.
2. Add document review, versioning, department filters, expiry, DOCX parsing, page-level citations and labelled retrieval evaluation. Resolve conflicting source policies before presenting them.
3. Extend the reconciliation scenarios to inventory, delivery, duplicate events and reports. Add manual incident investigation, ownership, merge and split, and semantic complaint matching.
4. Expand SLA rules to working calendars, pauses and reporting. Add notification preferences, mail preview, advanced KPI filters, exports, themes and complete browser coverage.
5. Complete the large synthetic organization seed, safe demo reset and Docker validation. The current local database uses the existing accounts plus one demo manager. Run the new revisions on a disposable PostgreSQL database before deployment.

