# Nexora IT Helpdesk AI

**College major project by [Krish Kumar](https://github.com/krish6587)**

[Open the hosted demo](https://it-helpdesk-ai-jy4r.onrender.com/login) · [Demo guide](DEMO_GUIDE.md) · [Architecture](ARCHITECTURE.md) · [API reference](API_DOCUMENTATION.md)

Nexora brings employee support, approvals and IT inventory into one service desk. An employee can ask a policy question, turn an unresolved issue into a ticket, or request equipment. Managers review requests and IT staff record what they delivered.

## Try the demo

Use fictional data. The hosted app may take a moment to wake up. Public registration creates a user account. An administrator assigns staff roles and departments under **People & Roles**.

| Role | What to try |
| --- | --- |
| User | Ask the AI Assistant a question, create a ticket, request a laptop and view assigned assets. |
| Manager | Review department requests, approve or reject eligible requests and track onboarding. Managers cannot approve their own requests. |
| Agent | Investigate tickets, record a resolution and fulfil approved requests using available inventory. |
| Admin | Manage roles, upload knowledge documents, maintain inventory, review the audit trail and restore missing assets. |

### Follow one issue from question to closure

1. As admin, upload the [sample policies](demo-knowledge/) to the knowledge base. Configure Groq for generated answers.
2. As a user, ask **How many annual leave days do Nexora employees get?** The sample policy gives full-time staff 18 paid days per calendar year.
3. Try an unresolved issue such as a laptop that cannot connect to Wi-Fi. Select **Create support ticket** and submit the issue.
4. As an agent, open **Manage Tickets**, record the fix and resolve the ticket.
5. Return to **My Tickets** as the user. Rate the response and confirm closure, or reopen the ticket if the problem persists.

### Explore the operating workflows

- **Employee onboarding** links a request to a registered employee. After approval, assigning a laptop and software licence to that employee can complete the matching checklist items. Email setup, workspace access, orientation and verification still need follow-up. Offboarding tracks access removal and asset returns.
- **Service Health and Incidents** use simulated Attendance, Payroll, ERP, Orders and Notifications services. Three consecutive failed checks trigger a P2 incident. Use the demo controls to simulate a failure and recovery, then inspect the incident history. No real company services are affected.
- **Backup & Recovery** previews an inventory snapshot and restores missing serial numbers as unassigned assets. Snapshots live in the same database and cover inventory only. A separate database backup is needed for disaster recovery.

## Run locally with Docker

Install Git and Docker Desktop with Linux containers enabled. In PowerShell, run the following for a fresh checkout.

~~~powershell
git clone https://github.com/krish6587/IT-Helpdesk-AI.git
cd IT-Helpdesk-AI
Copy-Item .env.example .env
~~~

Set a random persistent `SECRET_KEY` in `.env`. Add `GROQ_API_KEY` for generative troubleshooting. Keep secrets out of Git. The simulated services and database lookups work without a Groq key.

~~~powershell
docker compose up --build -d
docker compose exec backend python seed.py
docker compose exec backend python seed_workflows.py
~~~

Open the [local service desk](http://localhost:3000) or [API explorer](http://localhost:8000/docs). Use seed accounts only in a local demo database. Run `docker compose down` to stop the stack and keep its named volumes.

For an existing native Windows setup with dependencies installed in `backend/venv` and `frontend/node_modules`, run `Start-Demo.cmd` and open [port 3001](http://127.0.0.1:3001/login). The native API runs on port 8001.

## Inside the project

| Layer | Implementation |
| --- | --- |
| Web app | React, Vite, Tailwind CSS, Zustand and React Router |
| API | FastAPI, JWT authentication and role-based access checks |
| Data | SQLAlchemy, Alembic and PostgreSQL |
| AI assistant | LangGraph coordinates retrieval from ChromaDB and answer generation through Groq. |
| Deployment | Docker Compose for local demos, Render and Neon PostgreSQL for the hosted app |

See the [installation notes](INSTALLATION.md), [AI workflow](AI_WORKFLOW.md), [database schema](DATABASE_SCHEMA.md) and [project contributions](ORIGINAL_CONTRIBUTIONS.md).

## Ownership and permissions

Copyright © 2026 **Krish Kumar**. All rights reserved for my original contributions. See [LICENSE](LICENSE) for permissions and contact details.

The project builds on earlier work by samir-j. The [original copyright notice and license](THIRD_PARTY_NOTICES.txt) remain applicable to that work.
