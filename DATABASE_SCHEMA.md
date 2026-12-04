# Enterprise database additions

```mermaid
erDiagram
    MONITORED_SERVICES ||--o{ SERVICE_HEALTH_CHECKS : records
    MONITORED_SERVICES ||--o{ SERVICE_INCIDENTS : affects
    SERVICE_HEALTH_CHECKS ||--o| SERVICE_INCIDENTS : opens
    SERVICE_HEALTH_CHECKS o|--o| SERVICE_INCIDENTS : verifies
    SERVICE_INCIDENTS ||--o{ SERVICE_COMPLAINTS : groups
    DEMO_ORDERS ||--o| DEMO_PAYMENTS : receives
    DEMO_ORDERS ||--o| DEMO_RECOVERY_CASES : reconciles
```

The incident index permits one open incident per service. The incident and employee identifiers together uniquely identify a complaint. Health observations are indexed by service and timestamp. Assistant audit rows contain the authenticated user identifier, tool, outcome and timestamp. Complaint employee IDs and audit actor IDs reference legacy user identifiers at the application layer.

Synthetic orders and payments store positive amounts in INR minor units. An order has at most one payment and one recovery case. The case records the amount at detection, approval actor and time, execution actor, and verification time.
