import os

from celery import Celery

from config.settings.conf import SETTINGS_MODULE

os.environ.setdefault("DJANGO_SETTINGS_MODULE", SETTINGS_MODULE)

app = Celery("config")
# Settings with the CELERY_ prefix, e.g. CELERY_BROKER_URL.
app.config_from_object("django.conf:settings", namespace="CELERY")
# Finds tasks.py in every app from INSTALLED_APPS.
app.autodiscover_tasks()
