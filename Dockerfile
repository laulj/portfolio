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
    PORT=8000 \
    DEBUG=False \
    DATABASE_PATH=/data/db.sqlite3 \
    MEDIA_PATH=/data/media \
    SECRET_KEY_FILE=/data/secret_key

WORKDIR /app/portfolio

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --create-home app \
    && install -d -o app -g app /data

COPY portfolio/ ./
COPY --from=frontend /app/portfolio/frontend_build ./frontend_build
# The key is only for this command: the real one is read when the app starts
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput

# The app can write to /data and nowhere else. Mount a volume there to keep it.
USER app
EXPOSE 8000
CMD ["./start.sh"]
