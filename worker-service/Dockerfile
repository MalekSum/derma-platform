# ===========================================
# Service : Worker Asynchrone (Celery)
# ===========================================
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

# Dépendances système minimales
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Installation des dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source
COPY . .

# Lancement du worker Celery
CMD ["celery", "-A", "celery_app", "worker", \
     "--loglevel=info", \
     "--queues=dl_queue"]