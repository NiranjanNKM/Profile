#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -z "${DATABASE_URL:-}" ] && [ -z "${SCOUT_DB:-}" ]; then
    echo 'Starting public listings. Member accounts require a persistent database.'
    app=core.public:application
elif PGCONNECT_TIMEOUT="${PGCONNECT_TIMEOUT:-10}" python manage.py migrate --noinput; then
    app=core.wsgi:application
else
    echo "Member database initialization failed. Serving public listings only." >&2
    app=core.public:application
fi
exec gunicorn "$app" --no-control-socket --workers 2 --bind "0.0.0.0:${PORT:-10000}"
