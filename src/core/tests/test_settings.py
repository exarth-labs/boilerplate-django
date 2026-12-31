import os
import subprocess
import sys
from io import BytesIO, StringIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import RequestFactory, TestCase
from django.views.defaults import server_error
from PIL import Image

from src.services.accounts.models import User

SERVER = {
    'ENVIRONMENT': 'server', 'SECRET_KEY': 'k3y-' * 16, 'ALLOWED_HOSTS': 'example.com', 'SITE_URL': 'https://example.com',
    'FIELD_ENCRYPTION_KEYS': 'bmV3LWtleS1mb3ItdGhlLXNldHRpbmdzLXRlc3QtMDE=',
    'DB_NAME': 'x', 'DB_USER': 'x', 'DB_PASS': 'x', 'DB_HOST': 'localhost',
    'EMAIL_HOST': 'smtp.example.com', 'BEHIND_PROXY': 'False', 'STAFF_2FA_REQUIRED': 'True',  # given here, because .env is read too
}


def run(code, **values):
    """Run code in a new Python, where the settings load again with these values."""
    return subprocess.run(
        [sys.executable, '-c', code], cwd=settings.BASE_DIR, capture_output=True, text=True, timeout=60,
        env={'PATH': os.environ['PATH'], 'DJANGO_SETTINGS_MODULE': 'root.settings', **values},
    )


class ServerSettingsTests(TestCase):

    def test_good_values_start_and_are_secure(self):
        result = run(
            "import django; django.setup()\n"
            "from django.conf import settings as s\n"
            "from django.core.management import call_command\n"
            "call_command('check')\n"
            "print(s.DEBUG, s.SECURE_SSL_REDIRECT, s.SESSION_COOKIE_SECURE, s.CSRF_COOKIE_SECURE,"
            " s.SECURE_PROXY_SSL_HEADER, 'django_browser_reload' in s.INSTALLED_APPS)", **SERVER)
        self.assertIn('False True True True None False', result.stdout, result.stderr)

    def test_visitor_address_comes_from_the_proxy_only_behind_one(self):
        code = ("from django.conf import settings as s\n"
                "print(getattr(s, 'ALLAUTH_TRUSTED_PROXY_COUNT', 0), s.STAFF_2FA_REQUIRED,"
                " s.CACHES['default']['BACKEND'].split('.')[-1])")
        self.assertIn('0 True DatabaseCache', run(code, **SERVER).stdout)
        self.assertIn('1 True DatabaseCache', run(code, **{**SERVER, 'BEHIND_PROXY': 'True'}).stdout)

    def test_bad_values_stop_the_start(self):
        for bad in (
            {'SECRET_KEY': ''}, {'SECRET_KEY': 'short'}, {'ALLOWED_HOSTS': ''}, {'ALLOWED_HOSTS': '*'},
            {'FIELD_ENCRYPTION_KEYS': ''}, {'FIELD_ENCRYPTION_KEYS': 'short'}, {'SITE_URL': 'http://example.com'}, {'ENVIRONMENT': 'production'}, {'ENVIRONMENT': ''},
        ):
            with self.subTest(**bad):
                result = run('from root import settings', **{**SERVER, **bad})
                self.assertIn('ImproperlyConfigured', result.stderr)


class ProjectTests(TestCase):

    def test_migrations_match_the_models(self):
        call_command('makemigrations', check=True, dry_run=True, stdout=StringIO())

    def test_error_page_needs_no_database(self):
        with self.assertNumQueries(0):
            response = server_error(RequestFactory().get('/'))
        self.assertContains(response, 'Something went wrong', status_code=500)

    def test_uploaded_photo_loses_its_location(self):
        exif = Image.Exif()
        exif.get_ifd(0x8825)[2] = (31.0, 30.0, 0.0)  # GPS latitude
        photo = BytesIO()
        Image.new('RGB', (400, 300)).save(photo, 'JPEG', exif=exif)
        self.assertTrue(Image.open(photo).getexif().get_ifd(0x8825))

        with self.settings(STORAGES={
            **settings.STORAGES, 'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        }):
            user = User(username='sam', email='sam@example.com')
            user.profile_image.save('me.jpg', ContentFile(photo.getvalue()), save=False)
            saved = Image.open(user.profile_image)
        self.assertEqual(saved.size, (250, 250))
        self.assertFalse(saved.getexif())
