# Current implementation limits

- Monitoring handles five private demo endpoints. It uses three consecutive failures and one successful recovery check. Scheduled jobs run inside a single API worker.
- Incident grouping uses the active service ID. Connections to historical ticket records, case ownership, department analytics and semantic clustering remain open.
- Reconciliation handles a succeeded payment paired with a pending synthetic order. Cases use INR minor units and retain approval and verification timestamps. Inventory, notification delivery, duplicate events and reports remain open.
- Assistant tools cover ticket lookup, operational health and recovery evidence. The assistant supports confirmed laptop submissions. Other catalogue requests use the form.
- Existing document indexing remains in place. Approval, versioning, departmental visibility and page citations require a separate publishing workflow.
- PostgreSQL-backed workflow tests use an HTTP mock transport for probes. Real container networking and interactive browser flows require Docker Desktop validation.
