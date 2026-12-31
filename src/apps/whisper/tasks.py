import logging
from datetime import timedelta

from django.core.mail import send_mail
from django.db import transaction
from django.tasks import default_task_backend, task
from django.utils import timezone

from .models import EmailNotification

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
WAIT = timedelta(minutes=5)  # before the second attempt, and twice as long before the third


@task
def deliver(email_id):
    """Send one email of the log. Running it twice sends once: only the first run finds it waiting."""
    row = EmailNotification.objects.filter(pk=email_id)
    if not row.filter(status__in=('pending', 'retry')).update(status='sending', updated_at=timezone.now()):
        return
    email = row.get()
    try:
        send_mail(email.subject, email.body, None, [email.recipient], html_message=email.html or None)
    except Exception as error:
        logger.warning("Email %s was not sent: %s", email.pk, type(error).__name__)
        attempts = email.failed_attempts + 1
        again = attempts < MAX_ATTEMPTS and default_task_backend.supports_defer
        with transaction.atomic():
            row.update(status='retry' if again else 'failed', failed_attempts=attempts,
                       error_message=f'{type(error).__name__}: {error}'[:1000], updated_at=timezone.now())
            if again:
                deliver.using(run_after=timezone.now() + WAIT * attempts).enqueue(email.pk)
    else:
        row.update(status='sent', error_message='', updated_at=timezone.now())
