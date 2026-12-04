# Local installation on Windows

Use Docker Desktop with Linux containers. From PowerShell in the repository root, copy the example environment file if you need to configure Groq or retain login sessions across API restarts.

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec backend python seed.py
docker compose exec backend python seed_workflows.py
```

Open [the service desk](http://localhost:3000) or [interactive API documentation](http://localhost:8000/docs). The API container applies the Alembic operations migrations before startup. Startup initializes missing legacy tables using the existing SQLAlchemy models. Existing named volumes carry PostgreSQL and Chroma data between runs.

Set a stable, randomly generated `SECRET_KEY` in the root environment file to retain sessions across restarts. Blank values use a per-process key. Set `GROQ_API_KEY` to use existing generative troubleshooting. Database-backed assistant queries and both local demos work independently of Groq. Startup uses the built-in knowledge fallback unless `DOWNLOAD_REFERENCE_DATASETS` is enabled for a native backend session.

The Compose configuration enables local simulations. The five simulated service containers have only a private demo network. Web, API, and database host ports bind to loopback. Demo accounts are created only when the seed command is run and its credentials are for local use.

Stop containers with `docker compose down` to retain named volumes.
