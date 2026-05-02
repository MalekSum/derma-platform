import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('api-service')
app.config_from_object('django.conf:settings', namespace='CELERY')

app.conf.update(
    task_default_queue='dl_queue',
    task_routes={
        'process_diagnostic_task': {'queue': 'dl_queue'},
    },
    broker_connection_retry_on_startup=True,
)

app.autodiscover_tasks()