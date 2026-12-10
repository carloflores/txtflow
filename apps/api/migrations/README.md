# Alembic migrations

Run from `apps/api`:

```bash
.venv/bin/alembic upgrade head
.venv/bin/alembic revision --autogenerate -m "description"
```

Migrations are the only way schema changes reach environments. The API does not
create tables at startup.
