FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NETRA_ENV=development \
    NETRA_DATABASE_URL=sqlite:////app/data/netra.db

RUN groupadd --gid 10001 netra \
    && useradd --uid 10001 --gid netra --create-home netra

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
COPY docker-entrypoint.sh /usr/local/bin/netra-entrypoint

RUN pip install --upgrade pip \
    && pip install . \
    && mkdir -p /app/data \
    && chmod 755 /usr/local/bin/netra-entrypoint \
    && chown -R netra:netra /app

USER netra

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/api/v1/health', timeout=3)"

ENTRYPOINT ["netra-entrypoint"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
