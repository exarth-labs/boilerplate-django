from datetime import timedelta
from unittest.mock import patch

from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.throttling import UserRateThrottle

from src.apps.api.models import ApiKey
from src.apps.audit.models import AuditEvent
from src.apps.notes.models import Note

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
PASSWORD = 'Long-test-pass-91'
NOTES = '/api/v1/notes/'
KEYS = '/accounts/api-keys/'


class ApiCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='user', email='user@example.com', password=PASSWORD)
        cls.other = User.objects.create_user(username='other', email='other@example.com', password=PASSWORD)
        for user in (cls.user, cls.other):
            EmailAddress.objects.create(user=user, email=user.email, verified=True, primary=True)
            user.user_permissions.add(Permission.objects.get(codename='add_apikey'))
        cls.note = Note.objects.create(title='First', created_by=cls.other)
        cls.key, cls.text = ApiKey.make(cls.user, 'Test', 30)

    def setUp(self):
        cache.clear()  # the limits live there
        self.addCleanup(cache.clear)

    def allow(self, *codenames):
        self.user.user_permissions.add(*Permission.objects.filter(codename__in=codenames))

    def call(self, method='get', url=NOTES, data=None, key=None):
        return getattr(self.client, method)(
            url, data, content_type='application/json', headers={'Authorization': f'Bearer {key or self.text}'})


class KeyTests(ApiCase):

    def test_without_a_working_key_nothing_opens(self):
        self.allow('view_note')
        self.assertEqual(self.call().status_code, 200)
        self.assertEqual(self.client.get(NOTES).status_code, 401)
        prefix = self.key.prefix
        for bad in ('x', '.', prefix, f'{prefix}.', f'{prefix}.wrong', self.text + 'x', 'é.é'):
            with self.subTest(key=bad):
                self.assertEqual(self.call(key=bad).status_code, 401)

    def test_a_login_cookie_is_not_a_key(self):
        self.allow('view_note')
        self.client.force_login(self.user, backend=BACKEND)
        self.assertEqual(self.client.get(NOTES).status_code, 401)

    def test_a_key_stops_with_its_date_its_owner_and_the_permission(self):
        self.allow('view_note')
        ApiKey.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.call().status_code, 401)
        ApiKey.objects.update(expires_at=timezone.now() + timedelta(days=1))
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertEqual(self.call().status_code, 401)
        User.objects.filter(pk=self.user.pk).update(is_active=True)
        self.assertEqual(self.call().status_code, 200)
        self.user.user_permissions.remove(Permission.objects.get(codename='add_apikey'))
        self.assertEqual(self.call().status_code, 401)

    def test_the_key_is_not_in_the_database(self):
        secret = self.text.split('.')[1]
        self.assertNotIn(secret, str(ApiKey.objects.values().get()))

    def test_last_use_is_saved_at_most_once_a_minute(self):
        self.call()
        first = ApiKey.objects.get().last_used_at
        self.assertIsNotNone(first)
        self.call()
        self.assertEqual(ApiKey.objects.get().last_used_at, first)


class RuleTests(ApiCase):

    def test_each_action_needs_its_permission(self):
        one = f'{NOTES}{self.note.pk}/'
        for method, url, codename, good in (
            ('get', NOTES, 'view_note', 200), ('get', one, 'view_note', 200), ('options', NOTES, 'view_note', 200),
            ('post', NOTES, 'add_note', 201), ('patch', one, 'change_note', 200), ('delete', one, 'delete_note', 204),
        ):
            with self.subTest(method=method, url=url):
                self.user.user_permissions.set(Permission.objects.filter(codename='add_apikey'))
                data = {'title': 'New'} if method in ('post', 'patch') else None
                self.assertEqual(self.call(method, url, data).status_code, 403)
                self.allow(codename)
                self.assertEqual(self.call(method, url, data).status_code, good)

    def test_the_author_is_the_owner_of_the_key(self):
        self.allow('add_note')
        self.call('post', data={'title': 'New', 'created_by': self.other.pk, 'id': 999})
        note = Note.objects.get(title='New')
        self.assertEqual(note.created_by, self.user)
        self.assertNotEqual(note.pk, 999)

    def test_wrong_values_are_named(self):
        self.allow('add_note')
        response = self.call('post', data={'title': ''})
        self.assertEqual((response.status_code, list(response.json())), (400, ['title']))

    def test_pages_and_search(self):
        self.allow('view_note')
        Note.objects.bulk_create(Note(title=f'Note {number}') for number in range(250))
        self.assertEqual(len(self.call().json()['results']), 50)
        self.assertEqual(len(self.call(url=f'{NOTES}?page_size=100000').json()['results']), 200)
        self.assertEqual(self.call(url=f'{NOTES}?title=first').json()['count'], 1)

    def test_too_many_calls(self):
        self.allow('view_note')
        with patch.object(UserRateThrottle, 'THROTTLE_RATES', {'user': '2/min'}):
            self.assertEqual([self.call().status_code for _ in range(3)], [200, 200, 429])


class KeyPageTests(ApiCase):

    def log_in(self):
        self.client.force_login(self.user, backend=BACKEND)
        self.client.post(reverse('account_reauthenticate'), {'password': PASSWORD})

    def test_only_people_with_the_permission(self):
        self.assertRedirects(self.client.get(KEYS), f"{reverse('account_login')}?next={KEYS}")
        self.user.user_permissions.clear()
        self.client.force_login(self.user, backend=BACKEND)
        self.assertEqual(self.client.get(KEYS).status_code, 403)
        self.assertNotContains(self.client.get(reverse('accounts:profile')), KEYS)

    def test_new_key_is_shown_once_works_and_is_reported(self):
        self.log_in()
        self.allow('view_note')
        mail.outbox.clear()
        response = self.client.post(KEYS, {'name': 'Export', 'days': 30})
        text = response.context['new_key']
        self.assertContains(response, text)
        self.assertIn('no-store', response['Cache-Control'])
        self.assertNotContains(self.client.get(KEYS), text)
        self.assertEqual(self.call(key=text).status_code, 200)
        self.assertEqual(mail.outbox[0].to, [self.user.email])
        event = AuditEvent.objects.get(action='created', changes__kind='API key')
        self.assertNotIn(text, str(event.changes) + mail.outbox[0].body)

    def test_the_password_is_asked_first_and_then_the_key_is_made(self):
        self.client.force_login(self.user, backend=BACKEND)
        ask = self.client.post(KEYS, {'name': 'Export', 'days': 30}).url
        self.assertIn(reverse('account_reauthenticate'), ask)
        self.client.post(ask, {'password': 'wrong'})
        self.assertEqual(ApiKey.objects.count(), 1)
        response = self.client.post(ask, {'password': PASSWORD, 'next': KEYS})
        self.assertContains(response, 'Copy your new key now')
        self.assertContains(response, f'action="{KEYS}"')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(ApiKey.objects.filter(user=self.user, name='Export').count(), 1)

    def test_wrong_values_and_the_limit(self):
        self.log_in()
        self.client.post(KEYS, {'name': '', 'days': 30})
        self.client.post(KEYS, {'name': 'Export', 'days': 99999})
        self.assertEqual(ApiKey.objects.count(), 1)
        with patch('src.apps.api.views.MAX_KEYS', 1):
            self.assertContains(self.client.post(KEYS, {'name': 'Export', 'days': 30}), 'Delete one you do not use')
        self.assertEqual(ApiKey.objects.count(), 1)

    def test_people_delete_only_their_own_keys(self):
        self.allow('view_note')
        url = reverse('api:key_delete', args=[self.key.pk])
        self.client.force_login(self.other, backend=BACKEND)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.user, backend=BACKEND)
        self.assertContains(self.client.get(url), 'data-dialog-content')
        self.assertRedirects(self.client.post(url), KEYS)
        self.assertEqual(self.call().status_code, 401)

    def test_admin_shows_keys_to_superusers_only(self):
        self.user.is_staff = True
        self.user.save()
        self.client.force_login(self.user, backend=BACKEND)
        url = reverse('admin:api_apikey_changelist')
        self.assertEqual(self.client.get(url).status_code, 403)
        boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='x')
        self.client.force_login(boss, backend=BACKEND)
        self.assertEqual(self.client.get(url).status_code, 200)
        page = self.client.get(reverse('admin:api_apikey_change', args=[self.key.pk]))
        self.assertNotContains(page, self.key.digest)
