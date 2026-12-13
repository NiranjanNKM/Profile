#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -z "${DATABASE_URL:-}" ] && [ -z "${SCOUT_DB:-}" ]; then
    echo 'Starting public listings. Member accounts require a persistent database.'
    app=core.public:application
else
    python manage.py migrate --noinput
    app=core.wsgi:application
fi
exec gunicorn "$app" --no-control-socket --workers 2 --bind "0.0.0.0:${PORT:-10000}"
