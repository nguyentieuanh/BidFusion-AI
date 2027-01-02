FROM python:3.13-slim

WORKDIR /app

# System deps for psycopg2, pymupdf
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl && \
    rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install deps — create venv first, then copy app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# Copy app code AFTER venv is built (dockerignore excludes .venv)
COPY . .

# Start directly from venv — no uv run (avoids re-check)
CMD ["sh", "-c", ".venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000"]
