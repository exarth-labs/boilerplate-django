from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from src.apps.whisper.models import EmailNotification

from .stats import DAYS, user_stats

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


class DashboardTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', is_staff=True)
        for number, days in enumerate((0, 0, DAYS - 1, DAYS + 5)):
            user = User.objects.create_user(username=f'u{number}', email=f'u{number}@example.com', is_active=number > 0)
            User.objects.filter(pk=user.pk).update(date_joined=timezone.now() - timedelta(days=days))
        EmailNotification.objects.create(recipient='a@example.com', subject='Hello', status='sent')
        EmailNotification.objects.create(recipient='a@example.com', subject='Hello', status='failed')

    def open(self, *codenames):
        self.staff.user_permissions.set(Permission.objects.filter(codename__in=codenames))
        self.client.force_login(self.staff, backend=BACKEND)
        return self.client.get(reverse('dashboard:dashboard'))

    def test_numbers(self):
        stats = user_stats()
        self.assertEqual((stats['total'], stats['active'], stats['active_percent']), (5, 4, 80))
        self.assertEqual((stats['new'], stats['today'], stats['change'], len(stats['chart']['bars'])), (4, 3, 300, DAYS))
        self.assertEqual((stats['chart']['bars'][0]['count'], stats['chart']['bars'][-1]['count']), (1, 3))
        self.assertEqual((stats['chart']['top'], stats['chart']['bars'][-1]['height']), (4, 150))
        self.assertTrue(stats['growth_line'].startswith('0,') and stats['growth_line'].endswith('300,4'))

    def test_no_new_users_draws_an_empty_chart(self):
        User.objects.update(date_joined=timezone.now() - timedelta(days=400))
        self.assertEqual({bar['height'] for bar in user_stats()['chart']['bars']}, {0})
        self.assertIsNone(user_stats()['change'])

    def test_people_see_only_the_numbers_they_may_see(self):
        response = self.open()
        self.assertNotContains(response, 'Total users')
        self.assertNotContains(response, 'Emails sent')
        self.assertNotContains(response, 'u1@example.com')
        response = self.open('view_emailnotification')
        self.assertNotContains(response, 'Total users')
        self.assertContains(response, 'Failed')
        response = self.open('view_user')
        self.assertContains(response, 'Total users')
        self.assertContains(response, 'u1@example.com')
        self.assertNotContains(response, 'Emails sent')
