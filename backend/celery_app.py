from celery import Celery
from config import settings

celery_app = Celery(
    "createthrough",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["tasks.sync", "tasks.publish"],
)
celery_app.config_from_object("celeryconfig")
