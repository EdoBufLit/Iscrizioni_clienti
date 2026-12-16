# ── Stage 1: build the React SPA ──────────────────────────────────
FROM node:20-alpine AS frontend-build

WORKDIR /frontend
ENV NODE_OPTIONS=--max-old-space-size=1536

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# ── Stage 2: Python application ───────────────────────────────────
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt requirements.lock ./
# Install the reviewed, hash-locked dependency graph. requirements.txt stays
# the human-maintained input; requirements.lock is the reproducible artifact
# used by production builds.
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini init_db.py ./

# The runtime only serves the built SPA assets from stage 1.
COPY --from=frontend-build /frontend/dist /app/frontend/dist

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--timeout-graceful-shutdown", "15", "--no-access-log"]
