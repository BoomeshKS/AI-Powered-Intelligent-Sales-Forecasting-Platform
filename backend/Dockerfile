# Backend-only container optimized for InstaBox (frontend is hosted on Firebase Hosting).
# Build from repository root with:
#   docker build -f backend/Dockerfile -t salesgenie-api backend
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production \
    PORT=8000 \
    MODEL_DIR=/var/lib/salesgenie/models

WORKDIR /app

COPY requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY . /app/backend/
RUN sed -i 's/\r$//' /app/backend/start.sh && chmod +x /app/backend/start.sh \
    && useradd --system --create-home salesgenie \
    && mkdir -p /var/lib/salesgenie/models \
    && chown -R salesgenie:salesgenie /var/lib/salesgenie /app/backend

USER salesgenie
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/health')" || exit 1

CMD ["/app/backend/start.sh"]
