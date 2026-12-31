from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.urls import reverse

User = get_user_model()


class PageTests(TestCase):
    """Every page opens for a superuser and stays closed for everyone else."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username='admin', email='admin@example.com', password='x')
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', is_staff=True)
        cls.member = User.objects.create_user(username='member', email='member@example.com')
        cls.group = Group.objects.create(name='Editors')

    def private_urls(self):
        return [
            reverse('dashboard:dashboard'),
            reverse('accounts:user_list'),
            reverse('accounts:user_create'),
            reverse('accounts:user_detail', args=[self.member.pk]),
            reverse('accounts:user_delete', args=[self.member.pk]),
            reverse('accounts:user_update', args=[self.member.pk]),
            reverse('accounts:user-password-reset-view', args=[self.member.pk]),
            reverse('accounts:user_access', args=[self.member.pk]),
            reverse('accounts:group_list'),
            reverse('accounts:group_create'),
            reverse('accounts:group_update', args=[self.group.pk]),
            reverse('accounts:group_delete', args=[self.group.pk]),
            reverse('whisper:emailnotification-list'),
            reverse('core:site_settings'),
        ]

    def test_superuser_can_open_every_page(self):
        self.client.force_login(self.admin, backend='django.contrib.auth.backends.ModelBackend')
        for url in self.private_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_anonymous_is_sent_to_login(self):
        for url in self.private_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 302)

    def test_staff_without_permission_is_refused(self):
        self.client.force_login(self.staff, backend='django.contrib.auth.backends.ModelBackend')
        for url in self.private_urls():
            if url == reverse('dashboard:dashboard'):
                continue
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (403, 404))

    def test_public_pages_open_without_login(self):
        for name in ('website:home', 'account_login', 'account_signup', 'account_reset_password'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_search_engines_may_list_the_site_but_not_the_account_pages(self):
        self.assertContains(self.client.get('/robots.txt'), 'Disallow: /accounts/')

    def test_unknown_page_is_404(self):
        response = self.client.get('/no-such-page/')
        self.assertContains(response, 'Page not found', status_code=404)

    @override_settings(MAINTENANCE_MODE=True)
    def test_maintenance_mode_closes_the_site(self):
        self.assertContains(self.client.get('/'), 'Down for maintenance', status_code=503)

    def test_logout_needs_post(self):
        self.client.force_login(self.admin, backend='django.contrib.auth.backends.ModelBackend')
        self.client.get(reverse('account_logout'))
        self.assertIn('_auth_user_id', self.client.session)
        self.client.post(reverse('account_logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_user_list_filter_and_pages(self):
        User.objects.bulk_create(
            User(username=f'person{i}', email=f'person{i}@example.com') for i in range(60)
        )
        self.client.force_login(self.admin, backend='django.contrib.auth.backends.ModelBackend')
        response = self.client.get(reverse('accounts:user_list'), {'search': 'person'})
        self.assertContains(response, 'Page 1 of 2')
        self.assertContains(response, '?page=2&amp;search=person')
        self.assertNotContains(response, 'member@example.com')
