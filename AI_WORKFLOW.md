# Assistant workflow

```mermaid
flowchart TD
    Q[Authenticated conversation message] --> T{Explicit ticket request?}
    T -- Yes --> G[Existing LangGraph retrieval and troubleshooting]
    T -- No --> R{Recognized database lookup?}
    R -- Yes --> A[Authorize using the current user]
    A --> M[Read stored records or return access and data status]
    M --> L[Save response and tool audit]
    R -- No --> G
    G --> K{Explicit ticket selected?}
    K -- Yes --> H[Existing ticket creation]
    K -- No --> S[Return troubleshooting response]
    H --> S
```

Try “Show my tickets”, “Check status of INC20261204A123” with a real ticket number, or “Is the ERP service available?”. IT support can also ask “Explain recovery” followed by a synthetic order UUID. Recognized lookups use deterministic server-side routing. The recovery explanation reads the actual case, order and payment and reports when evidence is missing.

Existing troubleshooting uses Chroma and LangGraph, with Groq when configured. The advanced corporate policy workflow remains pending. See [limitations](LIMITATIONS.md).
