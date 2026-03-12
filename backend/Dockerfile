# ── Stage 1: base ────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc curl \
    && rm -rf /var/lib/apt/lists/*

# ── Stage 2: dependencies ────────────────────────────────────────────────────
FROM base AS dependencies

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ── Stage 3: development ─────────────────────────────────────────────────────
FROM dependencies AS development

# Hot-reload: source code is bind-mounted at runtime
COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ── Stage 4: test ────────────────────────────────────────────────────────────
FROM dependencies AS test

COPY . .

RUN pip install --no-cache-dir pytest pytest-asyncio pytest-cov pytest-mock

CMD ["pytest", "--tb=short", "-q"]

# ── Stage 5: production ──────────────────────────────────────────────────────
FROM dependencies AS production

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

COPY --chown=appuser:appuser . .

# Remove development files
RUN rm -rf tests/ .pytest_cache/ __pycache__/

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["gunicorn", "app.main:app", \
    "-k", "uvicorn.workers.UvicornWorker", \
    "-w", "4", \
    "--bind", "0.0.0.0:8000", \
    "--access-logfile", "-", \
    "--error-logfile", "-", \
    "--timeout", "120"]
