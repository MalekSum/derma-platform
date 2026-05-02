"""
Tâches Celery - envoie vers dl_queue
"""
import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(
    name='process_diagnostic_task',
    bind=True,
    max_retries=3,
    queue='dl_queue'
)
def process_diagnostic_task(self, diagnostic_id, image_url=None):
    """
    ✅ Reçoit image_url directement → plus de 401/404
    """
    logger.info(
        f"Tâche envoyée → dl_queue | "
        f"diagnostic={diagnostic_id} | image={image_url}"
    )
    return diagnostic_id