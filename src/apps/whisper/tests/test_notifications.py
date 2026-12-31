from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from django_tasks_db.models import DBTaskResult

from src.apps.whisper.main import resend, send_email
from src.apps.whisper.models import EmailNotification
from src.apps.whisper.tasks import MAX_ATTEMPTS, deliver
from src.core.bll import get_or_create_application

QUEUE = override_settings(TASKS={'default': {'BACKEND': 'django_tasks_db.DatabaseBackend'}})
SMTP = 'src.apps.whisper.tasks.send_mail'


def work():
    # The worker renews old connections, which would end the transaction of the test.
    with patch('django_tasks_db.management.commands.db_worker.close_old_connections'):
        call_command('db_worker', batch=True, interval=0, startup_delay=False, verbosity=0)


class SendTests(TestCase):

    def test_each_person_gets_their_own_email(self):
        send_email('Hello', 'Text', ['a@example.com', 'b@example.com', 'a@example.com'])
        self.assertEqual([message.to for message in mail.outbox], [['a@example.com'], ['b@example.com']])
        self.assertEqual(set(EmailNotification.objects.values_list('status', flat=True)), {'sent'})

    def test_links_are_complete_in_both_versions(self):
        send_email('Hello', 'Text', ['a@example.com'], link='/accounts/profile/', link_text='Open profile')
        message = mail.outbox[0]
        self.assertIn('Open profile: http://testserver/accounts/profile/', message.body)
        self.assertIn('href="http://testserver/accounts/profile/"', message.alternatives[0][0])

    def test_the_light_logo_is_used_without_a_main_one(self):
        app = get_or_create_application()
        app.logo_light = 'light.png'
        app.save()
        self.assertIn('/media/light.png"', send_email('Hello', 'Text', ['a@example.com'])[0].html)

    def test_text_from_people_is_escaped_and_cannot_add_headers(self):
        send_email('Hello\nBcc: x@example.com', '<script>x</script>', ['a@example.com'])
        self.assertEqual(mail.outbox[0].subject, 'Hello Bcc: x@example.com')
        self.assertNotIn('<script>', mail.outbox[0].alternatives[0][0])

    def test_failure_is_kept_in_the_log_and_does_not_reach_the_page(self):
        with patch(SMTP, side_effect=ConnectionError('refused')):
            email = send_email('Hello', 'Text', ['a@example.com'])[0]
        email.refresh_from_db()
        self.assertEqual((email.status, email.failed_attempts), ('failed', 1))
        self.assertIn('refused', email.error_message)

    def test_a_second_run_does_not_send_twice(self):
        email = send_email('Hello', 'Text', ['a@example.com'])[0]
        deliver.enqueue(email.pk)
        self.assertEqual(len(mail.outbox), 1)
        self.assertFalse(resend(email.pk))

    def test_only_a_stuck_send_can_be_sent_again(self):
        email = EmailNotification.objects.create(subject='Hello', recipient='a@example.com', status='sending')
        self.assertFalse(email.can_resend)
        self.assertFalse(resend(email.pk))
        EmailNotification.objects.update(updated_at=timezone.now() - timedelta(hours=1))
        email.refresh_from_db()
        self.assertTrue(email.can_resend)
        self.assertTrue(resend(email.pk))
        self.assertEqual(len(mail.outbox), 1)


@QUEUE
class WorkerTests(TestCase):

    def test_the_worker_sends_not_the_request(self):
        send_email('Hello', 'Text', ['a@example.com'])
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(EmailNotification.objects.get().status, 'pending')
        work()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(EmailNotification.objects.get().status, 'sent')

    def test_it_tries_again_later_and_then_stops(self):
        send_email('Hello', 'Text', ['a@example.com'])
        with patch(SMTP, side_effect=ConnectionError('refused')) as smtp:
            work()
            self.assertEqual(EmailNotification.objects.get().status, 'retry')
            work()
            self.assertEqual(smtp.call_count, 1)  # not due yet
            for _ in range(MAX_ATTEMPTS + 1):
                DBTaskResult.objects.filter(status='READY').update(run_after=timezone.now())
                work()
            self.assertEqual(smtp.call_count, MAX_ATTEMPTS)
        self.assertEqual(EmailNotification.objects.get().status, 'failed')
