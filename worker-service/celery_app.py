import os
from celery import Celery

app = Celery('worker-service')

app.conf.update(
    broker_url=os.environ.get(
        'CELERY_BROKER_URL',
        'amqp://admin:admin123@rabbitmq:5672/'
    ),
    result_backend='rpc://',
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_default_queue='dl_queue',
    broker_connection_retry_on_startup=True,

    imports=('tasks.dl_tasks',),

    task_routes={
        'process_diagnostic_task': {'queue': 'dl_queue'},
    },
)