#!/bin/sh
# Starts the app in the container. Everything worth keeping is in /data.
set -eu

# Without a SECRET_KEY, make one once and keep it, so that people stay signed in
if [ -z "${SECRET_KEY:-}" ] && [ ! -s "$SECRET_KEY_FILE" ]; then
    (umask 077 && python -c 'import secrets; print(secrets.token_urlsafe(50))' > "$SECRET_KEY_FILE")
fi

python manage.py migrate --noinput
# One process, so that all requests share the cached prices
exec gunicorn portfolio.wsgi:application --bind "0.0.0.0:$PORT" --workers 1 --threads 4
