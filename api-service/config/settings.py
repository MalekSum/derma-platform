"""
Configuration Django pour le service API métier.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-api-secret-key-change-in-production')
DEBUG = os.environ.get('DEBUG', '1') == '1'
ALLOWED_HOSTS = ['*']

# ===========================================
# Applications installées
# ===========================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Bibliothèques tierces
    'rest_framework',
    'corsheaders',
    'storages',
    'django_celery_results',           # Persistance des résultats Celery
    
    # Applications locales
    'apps.patients',
    'apps.diagnostics',
]

# ===========================================
# Middleware
# ===========================================
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',   # Doit être en premier
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Pour servir les fichiers statiques en production
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ===========================================
# Base de données PostgreSQL
# ===========================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'api_db'),
        'USER': os.environ.get('DB_USER', 'postgres'),
        'PASSWORD': os.environ.get('DB_PASSWORD', 'postgres'),
        'HOST': os.environ.get('DB_HOST', 'postgres-api'),
        'PORT': os.environ.get('DB_PORT', '5432'),
        'DISABLE_SERVER_SIDE_CURSORS': True,  # Améliore les performances pour les grandes requêtes
    }
}

# ===========================================
# Stockage S3 / MinIO
# ===========================================
DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', 'minioadmin')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', 'minioadmin')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME', 'diagnostic-images')
AWS_S3_ENDPOINT_URL = os.environ.get('AWS_S3_ENDPOINT_URL', 'http://minio:9000')
AWS_S3_REGION_NAME = os.environ.get('AWS_S3_REGION_NAME', 'us-east-1')
AWS_S3_USE_SSL = os.environ.get('AWS_S3_USE_SSL', 'False') == 'True'
AWS_QUERYSTRING_AUTH = False
AWS_S3_FILE_OVERWRITE = False

# ===========================================
# Configuration Celery
# ===========================================
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'amqp://admin:admin123@rabbitmq:5672/')
CELERY_RESULT_BACKEND = 'django-db'        # Persistance dans la base de données
CELERY_CACHE_BACKEND = 'django-cache'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'Europe/Paris'
CELERY_TASK_TRACK_STARTED = True
CELERY_RESULT_EXTENDED = True
CELERY_TASK_IGNORE_RESULT = False
CELERY_TASK_DEFAULT_QUEUE = 'dl_queue'
CELERY_TASK_ROUTES = {
    'process_diagnostic_task': {'queue': 'dl_queue'},
}

# ===========================================
# Services externes
# ===========================================
AUTH_SERVICE_URL = os.environ.get('AUTH_SERVICE_URL', 'http://auth-service:8000/auth/')
AI_SERVICE_URL = os.environ.get('AI_SERVICE_URL', 'http://ai-service:8000')
# ===========================================
# Django REST Framework
# ===========================================
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'apps.diagnostics.auth.JWTAuthenticationFromAuthService',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# ===========================================
# CORS
# ===========================================
CORS_ALLOW_ALL_ORIGINS = True   # Développement uniquement

# ===========================================
# Internationalisation
# ===========================================
LANGUAGE_CODE = 'fr'
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

# ===========================================
# Fichiers statiques
# ===========================================
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'  # Pour la compression et le cache busting

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SESSION_COOKIE_NAME = 'derma_api_sessionid'

# ============================================================
# STORAGE - MinIO
# ============================================================
USE_MINIO = os.environ.get('USE_MINIO', 'true').lower() == 'true'

if USE_MINIO:
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    
    AWS_ACCESS_KEY_ID       = os.environ.get('MINIO_ROOT_USER', 'minioadmin')
    AWS_SECRET_ACCESS_KEY   = os.environ.get('MINIO_ROOT_PASSWORD', 'minioadmin')
    AWS_STORAGE_BUCKET_NAME = os.environ.get('MINIO_BUCKET', 'diagnostic-images')
    
    # ✅ URL interne Docker (pour le worker)
    AWS_S3_ENDPOINT_URL = os.environ.get(
        'MINIO_ENDPOINT_INTERNAL',
        'http://minio:9000'
    )
    
    # ✅ URL externe (pour le browser) incluant le bucket !
    _external_domain = os.environ.get('MINIO_ENDPOINT_EXTERNAL', 'localhost:9000')
    AWS_S3_CUSTOM_DOMAIN = f"{_external_domain}/{AWS_STORAGE_BUCKET_NAME}"
    
    AWS_S3_FILE_OVERWRITE   = False
    AWS_DEFAULT_ACL         = 'public-read'
    AWS_S3_VERIFY           = False
    
    # ✅ URL publique des fichiers
    MEDIA_URL = f"http://{AWS_S3_CUSTOM_DOMAIN}/"