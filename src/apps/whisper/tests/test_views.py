from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.test import TestCase
from django.urls import reverse

from src.apps.whisper.models import EmailNotification

User = get_user_model()


class EmailNotificationViewTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='staff', email='staff@example.com', is_staff=True)
        cls.email = EmailNotification.objects.create(
            subject='Hello', body='Body', recipient='to@example.com', status='failed',
            template_name='whisper/email/email.html',
        )
        cls.retry_url = reverse('whisper:emailnotification-retry', args=[cls.email.pk])

    def login_with(self, *codenames):
        self.user.user_permissions.set(
            Permission.objects.filter(content_type__app_label='whisper', codename__in=codenames)
        )
        self.client.force_login(self.user, backend='django.contrib.auth.backends.ModelBackend')

    def test_list_opens_with_view_permission(self):
        self.login_with('view_emailnotification')
        response = self.client.get(reverse('whisper:emailnotification-list'))
        self.assertContains(response, 'to@example.com')

    def test_retry_sends_to_the_same_recipient(self):
        self.login_with('change_emailnotification')
        self.client.post(self.retry_url)
        self.email.refresh_from_db()
        self.assertEqual(self.email.status, 'sent')
        self.assertEqual(mail.outbox[0].to, ['to@example.com'])
        self.assertIn('Body', mail.outbox[0].body)
        self.assertEqual(EmailNotification.objects.count(), 1)

    def test_retry_is_refused_without_permission(self):
        self.login_with('view_emailnotification')
        self.assertEqual(self.client.post(self.retry_url).status_code, 403)
        self.assertEqual(mail.outbox, [])

    def test_retry_does_not_send_on_get(self):
        self.login_with('change_emailnotification')
        self.assertEqual(self.client.get(self.retry_url).status_code, 405)
        self.assertEqual(mail.outbox, [])
