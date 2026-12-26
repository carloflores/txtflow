#!/bin/sh
set -eu

# Wait for Postgres before running migrations. Compose healthchecks cover the
# normal case, but a slow first boot should not crash-loop the API.
python - <<'PY'
import os
import time

import psycopg

url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
for attempt in range(1, 31):
    try:
        with psycopg.connect(url, connect_timeout=3):
            print(f"database is ready after {attempt} attempt(s)", flush=True)
            break
    except Exception as exc:  # noqa: BLE001 - startup diagnostics
        print(f"waiting for database ({attempt}/30): {exc}", flush=True)
        time.sleep(2)
else:
    raise SystemExit("database did not become ready")
PY

alembic upgrade head

exec uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --proxy-headers \
  --forwarded-allow-ips='*'
