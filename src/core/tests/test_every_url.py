from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import URLPattern, get_resolver, reverse

from src.apps.notes.models import Note
from src.apps.whisper.models import EmailNotification

User = get_user_model()

# The only pages of ours that open without login. Add one here only on purpose.
PUBLIC = {'website:home', 'core:health', 'core:health_worker'}
# What a person without any permission may open: their own things.
OWN = {'accounts:cross-auth', 'accounts:profile'}


def our_urls(patterns=None, namespace=''):
    """The name and an address of every page in our own apps. Third-party apps have tests of their own."""
    for item in get_resolver().url_patterns if patterns is None else patterns:
        if isinstance(item, URLPattern):
            view = getattr(item.callback, 'view_class', None) or getattr(item.callback, 'cls', None) or item.callback
            if namespace and view.__module__.startswith('src.'):
                name = f'{namespace}:{item.name}'
                yield name, reverse(name, kwargs=dict.fromkeys(item.pattern.converters or item.pattern.regex.groupindex, 1))
        else:
            yield from our_urls(item.url_patterns, item.namespace or namespace)


class EveryUrlTests(TestCase):
    """A new page that forgets its permission check fails here, also when nobody wrote a test for it."""

    @classmethod
    def setUpTestData(cls):
        # The addresses above use the number 1. Without these rows a missing check would hide behind a 404.
        User.objects.create_user(pk=1, username='target', email='target@example.com', password='x')
        for model in (Group, Note, EmailNotification):
            model.objects.create(pk=1)

    def refused(self, allowed):
        urls = dict(our_urls())
        self.assertGreater(len(urls), 25)
        self.assertLessEqual(allowed, urls.keys())
        for name, url in urls.items():
            if name in allowed:
                continue
            for method in ('get', 'post', 'put', 'patch', 'delete'):
                with self.subTest(name=name, method=method):
                    yield getattr(self.client, method)(url)

    def test_visitors(self):
        for response in self.refused(PUBLIC):
            if response.status_code == 302:
                self.assertTrue(response.url.startswith(reverse('account_login')), response.url)
            else:
                self.assertIn(response.status_code, (401, 405))

    def test_people_without_permissions(self):
        for number, extra in enumerate(({}, {'is_staff': True})):
            user = User.objects.create_user(
                pk=number + 2, username=f'u{number}', email=f'u{number}@example.com', password='x', **extra)
            self.client.force_login(user, backend='django.contrib.auth.backends.ModelBackend')
            allowed = PUBLIC | OWN | ({'dashboard:dashboard'} if extra else set())
            for response in self.refused(allowed):
                self.assertIn(response.status_code, (401, 403, 404, 405))
