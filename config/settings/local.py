from .base import *  # noqa: F401,F403

# Emails are only printed to the terminal (to the Celery worker's terminal
# for emails sent from tasks). No real email service is connected.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
