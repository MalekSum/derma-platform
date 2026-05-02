# ===========================================
# Service : Intelligence Artificielle (FastAPI + Swin Transformer)
# ===========================================
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Dépendances système (OpenCV + curl pour healthcheck)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc \
        libgl1 \
        libglx-mesa0 \
        libglib2.0-0 \
        curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ✅ Installer PyTorch CPU-only AVANT les autres dépendances
# Cela évite de télécharger ~3 Go de librairies CUDA inutiles
RUN pip install --default-timeout=1000 --no-cache-dir \
    torch torchvision \
    --index-url https://download.pytorch.org/whl/cpu

# Installation des autres dépendances Python
COPY requirements.txt .
RUN pip install --default-timeout=1000 --no-cache-dir -r requirements.txt

# Copie du code source ET du modèle
COPY . .

# Vérifier que le modèle est présent
RUN python -c "import os; assert os.path.exists('model/best_model.pth'), 'ERREUR: model/best_model.pth manquant!'"

EXPOSE 8000

# Démarrage du serveur Uvicorn
CMD ["uvicorn", "app:app", \
     "--host", "0.0.0.0", \
     "--port", "8000"]
