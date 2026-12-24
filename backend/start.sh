#!/usr/bin/env sh
set -eu

if [ "${APP_ENV:-production}" = "production" ] && [ -z "${JWT_SECRET:-}" ]; then
  echo "ERROR: JWT_SECRET must be set to a random string of at least 32 characters." >&2
  exit 1
fi

echo "Running database migrations..."
python -m backend.migrations

echo "Starting SalesGenie AI API on 0.0.0.0:${PORT:-8000}..."
exec python -m uvicorn backend.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --proxy-headers \
  --forwarded-allow-ips='*'
