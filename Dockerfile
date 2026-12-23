# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Build stage: Python dependencies (into a virtualenv that is copied over) and
# the webpack bundles. Compiler headers and the JS toolchain stay here, they are
# not part of the published image.
# ---------------------------------------------------------------------------
FROM python:3.12-alpine3.20 AS builder

# Headers needed to build Pillow, plus the JS toolchain used by `npm run collect`
RUN apk add --no-cache gcc musl-dev zlib-dev jpeg-dev nodejs npm

WORKDIR /app

# Python dependencies into a venv that the runtime stage can copy
COPY requirements.txt ./
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# Frontend dependencies first, so this layer is reused while the app changes
COPY portfolio/package.json portfolio/package-lock.json ./portfolio/
RUN cd portfolio && npm ci

COPY . .

# DEBUG=True makes webpack leave the asset URLs to Django's staticfiles storage
# rather than baking an S3 domain into the bundles. It only applies to this RUN.
ENV PATH="/opt/venv/bin:$PATH"

RUN cd portfolio && DEBUG=True npm run collect

# ---------------------------------------------------------------------------
# Runtime stage
# ---------------------------------------------------------------------------
FROM python:3.12-alpine3.20

# Libraries Pillow needs at runtime
RUN apk add --no-cache libjpeg-turbo zlib \
    && adduser -D -h /app app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder --chown=app:app /app /app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app
USER app
EXPOSE 8000

# On start: apply the committed migrations, collect the static files, then serve
# the app on $PORT. The SQLite database lives inside the container.
CMD ["sh", "-c", "cd /app/portfolio && python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn portfolio.wsgi:application --bind 0.0.0.0:${PORT}"]
