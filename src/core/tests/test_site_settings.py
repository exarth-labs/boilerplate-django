from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from src.apps.audit.models import AuditEvent
from src.core.bll import get_or_create_application
from src.core.forms import ApplicationForm

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'
URL = '/site-settings/'
MEMORY = override_settings(STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})


def picture():
    data = BytesIO()
    Image.new('RGB', (20, 20)).save(data, 'PNG')
    return SimpleUploadedFile('logo.png', data.getvalue(), 'image/png')


@MEMORY
class SiteSettingsTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='x')
        cls.staff = User.objects.create_user(username='staff', email='staff@example.com', password='x', is_staff=True)

    def save(self, **values):
        return self.client.post(URL, {'name': 'Acme Shop', 'short_name': 'AS', **values}, follow=True)

    def test_only_superusers(self):
        self.assertRedirects(self.client.get(URL), f"{reverse('account_login')}?next={URL}")
        self.client.force_login(self.staff, backend=BACKEND)
        self.assertEqual(self.client.get(URL).status_code, 404)
        self.assertEqual(self.save().status_code, 404)
        self.assertNotEqual(get_or_create_application().name, 'Acme Shop')

    def test_change_shows_on_the_site_and_in_the_audit_log(self):
        self.client.force_login(self.boss, backend=BACKEND)
        self.assertContains(self.save(logo=picture()), 'The site settings are saved.')
        app = get_or_create_application()
        self.assertEqual(app.name, 'Acme Shop')
        self.assertContains(self.client.get('/'), app.logo.url)
        event = AuditEvent.objects.filter(target='Site settings').get()
        self.assertEqual(event.changes['name'], ['Django Boilerplate', 'Acme Shop'])
        self.assertEqual(event.actor, self.boss)

    def test_wrong_values_save_nothing(self):
        self.client.force_login(self.boss, backend=BACKEND)
        with patch.object(ApplicationForm, 'IMAGE_MAX_BYTES', 10):
            self.assertContains(self.save(logo=picture()), 'larger than 2 MB')
        self.assertContains(self.save(logo=SimpleUploadedFile('x.png', b'<script>')), 'valid image')
        self.save(name='')
        self.assertEqual(get_or_create_application().name, 'Django Boilerplate')
