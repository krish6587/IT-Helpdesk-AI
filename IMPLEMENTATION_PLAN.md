# Enterprise service desk implementation plan

The baseline application has employee chat, LangGraph routing, Chroma retrieval, ticket messaging, administration analytics, document upload, and JWT login. It uses SQLAlchemy startup schema creation even though Alembic is installed. Monitoring, incidents, approvals, inventory, and business reconciliation have no existing relational models. Ticket update and conversation ownership checks need to be enforced centrally. Docker starts Redis despite no queue consumer and requires a local backend environment file. The existing embedding function hashes text locally, while the dependency list installs Sentence Transformers and PyTorch. Consolidate dependencies around imports and supported runtime paths.

1. Secure existing ticket and conversation endpoints. Preserve the legacy role values and user records. Introduce additive migrations for each feature and validate against an existing database and a clean database.
2. Deliver the outage demo with fixed local service targets, persisted health samples, threshold-based incident creation, employee complaint linking, and recovery verification.
3. Deliver business reconciliation with delayed-state detection, recorded evidence, approval and transactional idempotent recovery.
4. Deliver the service catalogue, departmental approvals, asset allocation and scoped assistant actions with confirmation and audit records.
5. Add dependent onboarding and offboarding tasks, SLA tracking, notifications and a reviewed knowledge publishing workflow.
6. Build role-specific views and analytics over stored data. Seed the fictional organization and verify all five demos, migration paths and supported frontend flows.
7. Finish developer, operator, project and viva documentation. Record validation evidence and remaining work in PROGRESS.md and TEST_REPORT.md.
