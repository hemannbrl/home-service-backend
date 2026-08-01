FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements/ requirements/
ARG REQUIREMENTS=local
RUN pip install --upgrade pip && pip install -r requirements/${REQUIREMENTS}.txt

COPY . .

RUN chmod +x scripts/entrypoint.sh

# Run as an unprivileged user (defense in depth — a compromised process is not root).
RUN useradd --system --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

ENTRYPOINT ["scripts/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]

# HSI-24: dedicated PDF-worker image with headless Chromium installed, so the
# Playwright renderer works out of the box. Build with:
#   docker build --target pdf --build-arg REQUIREMENTS=production -t hs-pdf-worker .
FROM base AS pdf
# Chromium install needs root + apt; put browsers in a world-readable shared path
# so the unprivileged runtime user can launch them.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
USER root
RUN pip install playwright \
    && playwright install --with-deps chromium \
    && chmod -R a+rx /ms-playwright
USER appuser
CMD ["celery", "-A", "config", "worker", "-l", "info", "-Q", "pdf", "--concurrency", "1"]
