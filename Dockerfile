FROM node:22-alpine AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates build-essential libpq-dev && rm -rf /var/lib/apt/lists/*
ENV PGSSLROOTCERT=/etc/ssl/certs/ca-certificates.crt
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=ui /ui/dist ./public
ENV PYTHONUNBUFFERED=1
CMD ["sh", "-c", "alembic upgrade head && python hosted_init.py && exec uvicorn hosted:app --host 0.0.0.0 --port ${PORT:-10000}"]
