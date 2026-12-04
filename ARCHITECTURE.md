# Enterprise service desk architecture

```mermaid
flowchart LR
    UI[React service desk] --> API[FastAPI and JWT authorization]
    API --> DB[(PostgreSQL)]
    API --> Tools[Database-backed assistant lookups]
    Tools --> DB
    API --> Graph[Existing LangGraph troubleshooting]
    Graph --> Chroma[(Chroma knowledge index)]
    Graph --> Groq[Groq when configured]
    Monitor[Scheduled health checks] --> Demo[Five private Compose demo services]
    Monitor --> DB
    Recon[Scheduled payment reconciliation] --> DB
```

The monitor probes known demo container names. It takes a row lock per service and stores each observation and its incident transition in the same transaction. A partial unique index constrains active incidents to one per service. Employees can attach one report per incident. The opening and recovery checks remain linked after restoration.

```mermaid
stateDiagram-v2
    [*] --> Unknown
    Unknown --> Operational: successful probe
    Operational --> Degraded: failed or slow probe
    Degraded --> Unavailable: three consecutive failures
    Unavailable --> Operational: successful probe verifies recovery
    Unavailable --> Degraded: slow successful probe verifies recovery
```

The reconciliation job compares synthetic order and payment records after a processing grace period. A recovery case is unique per order. On execution, row locks protect the case, order and payment. The service checks approval and validates the stored evidence before updating and rereading the order. The confirmation and verification marker commit together.

```mermaid
flowchart LR
    P[Payment succeeded and order pending] --> W[Wait for processing grace period]
    W --> C[Record recovery case]
    C --> A[IT approval]
    A --> E[Validate evidence and confirm order]
    E --> V[Read back state and record verification]
```

The assistant routes recognized read queries to server code using the authenticated identity. Ticket lookups are scoped to their requester. Recovery evidence is restricted to support staff. Other queries use the original LangGraph workflow. Tool records store lookup name, user, timestamp and outcome.
