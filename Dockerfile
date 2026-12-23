# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Frontend: the pages, built with Vite
# ---------------------------------------------------------------------------
FROM node:24-slim AS frontend

WORKDIR /app/frontend

# Dependencies first, so this layer is reused while the app changes
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build

# ---------------------------------------------------------------------------
# Runtime: no JS toolchain and no compilers
# ---------------------------------------------------------------------------
FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app/portfolio

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --create-home app \
    && chown app:app .

COPY --chown=app:app portfolio/ ./
COPY --from=frontend --chown=app:app /app/portfolio/frontend_build ./frontend_build

USER app
EXPOSE 8000

# On start: apply the committed migrations, collect the static files, then serve
# the app on $PORT. The SQLite database lives inside the container.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn portfolio.wsgi:application --bind 0.0.0.0:${PORT}"]
