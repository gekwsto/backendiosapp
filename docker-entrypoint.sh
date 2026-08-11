#!/bin/sh
set -e

echo "Waiting for database..."
python -c "
import time
import sqlalchemy
from app.core.config import get_settings

settings = get_settings()
for attempt in range(30):
    try:
        sqlalchemy.create_engine(settings.DATABASE_URL).connect().close()
        break
    except Exception as exc:
        print(f'  db not ready yet ({exc}), retrying...')
        time.sleep(1)
else:
    raise SystemExit('Database never became ready.')
"

echo "Running migrations..."
alembic upgrade head

exec "$@"
