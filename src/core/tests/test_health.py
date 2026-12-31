from datetime import timedelta
from unittest.mock import patch

from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django_tasks_db.models import DBTaskResult

from src.apps.whisper.main import send_email


class HealthTests(TestCase):

    def test_open_to_a_monitor_and_never_cached(self):
        response = self.client.get(reverse('core:health'))
        self.assertEqual((response.status_code, response.json()), (200, {'status': 'ok'}))
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.post(reverse('core:health')).status_code, 405)

    def test_broken_database_gives_503_without_the_reason(self):
        with patch('src.core.health.connection.cursor', side_effect=OperationalError('password for db_user')), \
                self.assertLogs('src.core.health', 'ERROR'):
            response = self.client.get(reverse('core:health'))
        self.assertEqual(response.status_code, 503)
        self.assertNotIn('db_user', response.content.decode())

    @override_settings(TASKS={'default': {'BACKEND': 'django_tasks_db.DatabaseBackend'}})
    def test_worker_is_reported_when_a_task_waits_too_long(self):
        url = reverse('core:health_worker')
        send_email('Hello', 'Text', ['a@example.com'])
        self.assertEqual(self.client.get(url).status_code, 200)
        old = timezone.now() - timedelta(hours=1)
        DBTaskResult.objects.update(enqueued_at=old)
        self.assertEqual(self.client.get(url).status_code, 503)
        DBTaskResult.objects.update(run_after=timezone.now() + timedelta(hours=1))  # planned for later
        self.assertEqual(self.client.get(url).status_code, 200)
        DBTaskResult.objects.update(run_after=old)
        self.assertEqual(self.client.get(url).status_code, 503)
        DBTaskResult.objects.update(status='SUCCESSFUL')
        self.assertEqual(self.client.get(url).status_code, 200)
