"""Addresses for a monitor. They say only whether things work: the reason is in the server's log."""
import logging
from datetime import timedelta

from django.db import connection
from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django_tasks_db.models import DBTaskResult, get_date_max

logger = logging.getLogger(__name__)

LATE = timedelta(minutes=10)


def check_database():
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
    return True


def check_worker():
    """False when a task waits longer than LATE, so no worker is running or it cannot keep up."""
    limit = timezone.now() - LATE
    return not DBTaskResult.objects.filter(status='READY').filter(
        Q(run_after=get_date_max(), enqueued_at__lt=limit) | Q(run_after__lt=limit)).exists()


def answer(check):
    try:
        good = check()
    except Exception:
        logger.exception("Health check failed")
        good = False
    return JsonResponse({'status': 'ok' if good else 'error'}, status=200 if good else 503)


@require_safe
@never_cache
def site(request):
    return answer(check_database)


@require_safe
@never_cache
def worker(request):
    return answer(check_worker)
