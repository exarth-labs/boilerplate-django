import re

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


class AdminLookTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='x')
        cls.member = User.objects.create_user(username='member', email='member@example.com')
        cls.group = Group.objects.create(name='Editors')

    def setUp(self):
        self.client.force_login(self.boss, backend=BACKEND)

    def test_logo_and_links(self):
        response = self.client.get(reverse('admin:index'))
        self.assertContains(response, 'img/logo-dark-theme.png')
        self.assertContains(response, reverse('dashboard:dashboard'))
        self.assertNotContains(response, 'user2-160x160.jpg')  # Jazzmin's stock photo for people without one

    def test_pages_work_under_the_strict_policy(self):
        user = [self.member.pk]
        urls = [
            reverse('admin:index'),
            reverse('admin:accounts_user_changelist'),
            reverse('admin:accounts_user_add'),
            reverse('admin:accounts_user_change', args=user),
            reverse('admin:accounts_user_delete', args=user),
            reverse('admin:accounts_user_history', args=user),
            reverse('admin:auth_group_change', args=[self.group.pk]),
            reverse('admin:audit_auditevent_changelist'),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn('unsafe', response.headers['Content-Security-Policy'])
                self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
                html = response.content.decode()
                self.assertNotRegex(html, r'\s(on[a-z]+|style)="')
                self.assertNotIn('<style', html)
                self.assertNotRegex(html, r'(src|<link[^>]*href)="(https?:)?//')
                for tag in re.findall(r'<script[^>]*>', html):
                    self.assertTrue('src=' in tag or 'application/json' in tag, tag)

    def test_jazzmin_files_come_before_djangos(self):
        self.assertIn('jazzmin', finders.find('admin/js/popup_response.js'))
