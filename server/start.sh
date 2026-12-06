#!/bin/sh

# wait for database to be ready
echo "Waiting for database to be ready..."
while ! nc -z "${DB_HOST:-postgres}" "${DB_PORT:-5432}"; do
  sleep 1
done
echo "Database is ready!"

# run database migrations
# Kubernetes runs migrations once in a Job and sets RUN_MIGRATIONS=false on the replicas.
if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  echo "Running database migrations..."
  uv run alembic upgrade head
fi

# start application
echo "Starting application..."
exec uv run uvicorn main:api --host 0.0.0.0 --port 5678
