# Viva questions

| Question | Answer |
| --- | --- |
| How do concurrent probes avoid duplicate incidents? | Each service update takes a row lock. A PostgreSQL partial unique index permits one incident with a null recovery timestamp per service. |
| How does the application verify recovery? | It persists the successful post-outage probe and references its ID on the incident. |
| Why wait before opening a reconciliation case? | An order may be pending briefly while normal processing completes. The demonstration waits 15 seconds from payment before treating it as an inconsistency. |
| What makes retries idempotent? | Each order has one recovery case. The execution transaction locks it and returns its stored verification for a previously confirmed order. |
| How does the assistant enforce permissions? | The API uses the authenticated user's identity and role. Ticket queries include a requester filter, and recovery evidence requires a staff role. |
| What would be needed for production operations? | A separately managed job worker, durable notifications and audit, retention policy, incident ownership, and production configuration and validation. |
