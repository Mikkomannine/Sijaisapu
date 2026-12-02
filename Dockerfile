# syntax=docker/dockerfile:1

# --- Stage 1: build the frontend -------------------------------------------
FROM node:24-alpine AS web
WORKDIR /src

# Install dependencies first so this layer is cached when only code changes.
COPY package.json package-lock.json ./
COPY frontend/package.json frontend/
RUN npm ci

COPY frontend/ frontend/
RUN npm run build -w frontend

# --- Stage 2: Python runtime serving API and frontend -----------------------
FROM python:3.12-slim AS app

# uv pinned to the same version used locally and in CI.
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Runtime dependencies only, from the lock file (cached unless the lock changes).
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

COPY backend/app ./app
COPY --from=web /src/frontend/dist ./static

ENV FRONTEND_DIST=/app/static \
    DATABASE_URL=sqlite:////app/data/sijaisapu.db

RUN useradd --system --no-create-home app \
    && mkdir -p /app/data \
    && chown app:app /app/data

USER app
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
