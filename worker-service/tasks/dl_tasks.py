import requests
import logging
import os
from celery_app import app

logger = logging.getLogger(__name__)

API_SERVICE_URL = os.environ.get('API_SERVICE_URL', 'http://api-service:8000')
AI_SERVICE_URL  = os.environ.get('AI_SERVICE_URL',  'http://ai-service:8000')
INTERNAL_SECRET = os.environ.get('INTERNAL_SECRET', 'internal-secret-key-derma-2024')

# ✅ Headers pour appels internes
INTERNAL_HEADERS = {
    'X-Internal-Secret': INTERNAL_SECRET,
    'Content-Type':      'application/json',
}


@app.task(
    name='process_diagnostic_task',  # ✅ Même nom
    bind=True,
    max_retries=3,
    queue='dl_queue'                 # ✅ Même queue
)
def process_diagnostic_task(self, diagnostic_id, image_url=None):
    """
    ✅ Reçoit image_url directement — plus de 401/404 !
    """
    logger.info(f"=== WORKER | diagnostic={diagnostic_id} | image={image_url} ===")

    # ──────────────────────────────────────────
    # ÉTAPE 1 : Vérifier l'image_url
    # ──────────────────────────────────────────
    if not image_url:
        logger.error("Pas d'image_url fournie")
        _mark_failed(diagnostic_id)
        return {'status': 'failed', 'reason': 'no_image_url'}

    # ──────────────────────────────────────────
    # ÉTAPE 2 : Télécharger l'image
    # ──────────────────────────────────────────
    # Correction réseau Docker et Signature SSL
    # On se connecte à minio:9000
    if 'localhost:9000' in image_url:
        image_url = image_url.replace('localhost:9000', 'minio:9000')
    
    if image_url.startswith('https://minio:9000'):
        image_url = image_url.replace('https://minio:9000', 'http://minio:9000')

    # LE FIX ULTIME : On retire la signature S3 (?AWSAccessKeyId=...)
    # MinIO est configuré en 'public download', donc sans signature ça passe !
    image_url = image_url.split('?')[0]

    try:
        logger.info(f"Téléchargement: {image_url}")
        img_resp = requests.get(image_url, timeout=30)
        img_resp.raise_for_status()
        image_bytes = img_resp.content
        logger.info(f"Image téléchargée: {len(image_bytes)} bytes")

    except Exception as exc:
        logger.error(f"Erreur téléchargement: {exc}")
        raise self.retry(exc=exc, countdown=30)

    # ──────────────────────────────────────────
    # ÉTAPE 3 : Appeler l'AI-service
    # ──────────────────────────────────────────
    try:
        logger.info(f"Appel AI-service: {AI_SERVICE_URL}/predict")
        ai_resp = requests.post(
            f"{AI_SERVICE_URL}/predict",
            files={'file': ('image.jpg', image_bytes, 'image/jpeg')},
            timeout=120
        )
        ai_resp.raise_for_status()
        ai_result = ai_resp.json()
        logger.info(f"✅ Résultat IA: {ai_result}")

    except Exception as exc:
        logger.error(f"Erreur AI-service: {exc}")
        _mark_failed(diagnostic_id)
        raise self.retry(
            exc=exc,
            countdown=60 * (2 ** self.request.retries)
        )

    # ──────────────────────────────────────────
    # ÉTAPE 4 : Mettre à jour le diagnostic
    # ──────────────────────────────────────────
    try:
        update_data = {
            'prediction':        ai_result.get('class'),
            'confidence':        ai_result.get('confidence'),
            'all_probabilities': ai_result.get('all_probabilities'),
            'status':            'completed',
        }

        # Ajouter le Grad-CAM si disponible
        gradcam_b64 = ai_result.get('gradcam_image')
        if gradcam_b64:
            update_data['gradcam_image'] = gradcam_b64

        update_resp = requests.patch(
            f"{API_SERVICE_URL}/api/diagnostics/{diagnostic_id}/update_result/",
            headers=INTERNAL_HEADERS,
            json=update_data,
            timeout=30   # plus long car gradcam_image peut être volumineux
        )
        update_resp.raise_for_status()
        logger.info(f"✅ Diagnostic {diagnostic_id} complété!")

        return {
            'diagnostic_id': diagnostic_id,
            'prediction':    ai_result.get('class'),
            'confidence':    ai_result.get('confidence'),
            'status':        'completed'
        }

    except Exception as exc:
        logger.error(f"Erreur mise à jour: {exc}")
        _mark_failed(diagnostic_id)
        raise self.retry(exc=exc, countdown=30)



def _mark_failed(diagnostic_id):
    """Marque le diagnostic comme échoué"""
    try:
        requests.patch(
            f"{API_SERVICE_URL}/api/diagnostics/{diagnostic_id}/update_result/",
            headers=INTERNAL_HEADERS,
            json={'status': 'failed'},
            timeout=5
        )
        logger.warning(f"Diagnostic {diagnostic_id} → failed")
    except Exception as e:
        logger.error(f"Impossible de marquer failed: {e}")