# Enterprise API additions

All routes use bearer authentication. The running API exposes request schemas in [Swagger UI](http://localhost:8000/docs).

| Method and path | Audience | Result |
| --- | --- | --- |
| `GET /api/operations/services` | Signed-in users | Current health and available demo controls |
| `GET /api/operations/services/{id}/history` | Signed-in users | Last 60 probe records for one known service |
| `GET /api/operations/incidents` | Signed-in users | Recent incidents, report counts and the caller’s participation flag |
| `POST /api/operations/services/{id}/complaints` | Signed-in users | Links an impact report to an active incident |
| `PUT /api/operations/services/{id}/maintenance` | IT support and admins | Enables or ends monitoring maintenance |
| `PUT /api/operations/demo/attendance` | IT support and admins | Toggles availability for the local demo |
| `GET /api/business/recovery` | IT support and admins | Current synthetic recovery cases and evidence |
| `POST /api/business/demo/payment-mismatch` | IT support and admins | Creates a synthetic mismatch while demo controls are enabled |
| `PUT /api/business/recovery/{id}/approval` | IT support and admins | Records approval idempotently |
| `PUT /api/business/recovery/{id}/execution` | IT support and admins | Confirms an approved order and returns verification |

Recovery cases return conflict responses when approval is missing or stored evidence has changed. The UI displays these errors and preserves the previous state.
