# Backend API + in-process worker. Build from the repository ROOT (requirements.txt lives there):
#   docker build -f backend/Dockerfile -t talentflow-api .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY backend/ ./backend/
WORKDIR /srv/backend

# Never run as root.
RUN useradd --create-home --uid 10001 app && chown -R app /srv
USER app

ENV ENVIRONMENT=production PORT=8000
EXPOSE 8000

# Migrations first (idempotent), then the API. Render's free plan has no pre-deploy step,
# so this is the reliable place to run them. A failed migration stops the deploy.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
