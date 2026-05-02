# ===========================================
# Service : Authentification (Django + JWT)
# ===========================================
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dépendances système (PostgreSQL + curl pour healthcheck)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
        postgresql-client \
        curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Installation des dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copie du code source
COPY . .

EXPOSE 8000

# Commande de démarrage : migrations + Gunicorn
CMD ["sh", "-c", "\
    echo 'Waiting for database...' && \
    until pg_isready -h postgres-auth -p 5432 -U postgres 2>/dev/null; do \
        echo 'DB not ready, waiting...' && sleep 2; \
    done && \
    echo 'Database is ready!' && \
    python manage.py makemigrations users && \
    python manage.py makemigrations && \
    python manage.py collectstatic --noinput && \
    python manage.py migrate && \
    gunicorn config.wsgi:application \
        --bind 0.0.0.0:8000 \
        --workers 2 \
        --timeout 60"]