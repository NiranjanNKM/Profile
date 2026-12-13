#!/bin/sh
# Run from scout/ on one Linux instance behind a trusted HTTPS proxy.
set -eu
umask 077
: "${SCOUT_DB:?Set a private absolute database path}"
: "${SCOUT_SECRET:?Provide a persistent high-entropy key through your secret manager}"
export SCOUT_FEED="${SCOUT_FEED:-$(dirname "$SCOUT_DB")/public-jobs.json}"
python manage.py migrate --noinput
python manage.py clearsessions
python -u manage.py refresh_jobs --watch &
collector=$!
gunicorn core.wsgi:application --no-control-socket --workers 2 --bind "0.0.0.0:${PORT:-8000}" &
web=$!
stop(){ kill "$collector" "$web" 2>/dev/null || true; }
trap stop EXIT
trap 'exit 0' INT TERM
while kill -0 "$collector" && kill -0 "$web"; do sleep 3; done
exit 1
