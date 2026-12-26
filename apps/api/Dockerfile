FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md alembic.ini ./
COPY app ./app
COPY migrations ./migrations

RUN pip install --no-cache-dir .

COPY docker-entrypoint.sh /usr/local/bin/txtflow-entrypoint
RUN chmod +x /usr/local/bin/txtflow-entrypoint \
    && useradd --create-home --uid 10001 txtflow

USER txtflow

EXPOSE 8000

ENTRYPOINT ["txtflow-entrypoint"]
