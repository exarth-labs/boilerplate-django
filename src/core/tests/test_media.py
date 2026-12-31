import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
LOGO = 'core/application/images/logo.png'
PROFILE = 'accounts/images/profiles/sam.png'
OTHER = 'contracts/secret.pdf'


class MediaTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.sam = User.objects.create_user(username='sam', email='sam@example.com', profile_image=PROFILE)
        cls.other = User.objects.create_user(username='other', email='other@example.com')
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', is_staff=True)
        cls.staff.user_permissions.add(Permission.objects.get(codename='view_user'))
        cls.admin = User.objects.create_superuser(username='admin', email='admin@example.com', password='x')

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in (LOGO, PROFILE, OTHER):
            file = Path(folder.name, name)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b'data')
        settings = override_settings(MEDIA_ROOT=folder.name)
        settings.enable()
        self.addCleanup(settings.disable)

    def status(self, user, path):
        self.client.logout()
        if user:
            self.client.force_login(user, backend=BACKEND)
        response = self.client.get(f'/media/{path}')
        if response.streaming:
            response.getvalue()  # reads and closes the file
        return response.status_code

    def test_who_can_open_what(self):
        for user, logo, profile, other in (
            (None, 200, 404, 404),
            (self.other, 200, 404, 404),
            (self.sam, 200, 200, 404),
            (self.staff, 200, 200, 404),
            (self.admin, 200, 200, 200),
        ):
            with self.subTest(user=user):
                self.assertEqual(
                    (self.status(user, LOGO), self.status(user, PROFILE), self.status(user, OTHER)),
                    (logo, profile, other),
                )

    def test_path_tricks_are_refused(self):
        for path in (
            f'core/application/images/../../../{PROFILE}',
            f'core/application/images/%2e%2e/%2e%2e/%2e%2e/{PROFILE}',
            f'/{PROFILE}',
            '../manage.py',
            'core/application/images/../../../../manage.py',
            'core/application/images/',
        ):
            with self.subTest(path=path):
                self.assertEqual(self.status(None, path), 404)

    def test_private_file_is_not_kept_by_shared_caches(self):
        self.client.force_login(self.sam, backend=BACKEND)
        response = self.client.get(f'/media/{PROFILE}')
        self.assertEqual(response.getvalue(), b'data')
        self.assertIn('private', response['Cache-Control'])
