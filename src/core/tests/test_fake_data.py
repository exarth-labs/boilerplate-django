from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django_tasks_db.models import DBTaskResult

from src.apps.api.models import ApiKey
from src.apps.audit.models import AuditEvent
from src.apps.notes.models import Note
from src.apps.whisper.models import EmailNotification

User = get_user_model()
MODELS = (User, Group, Note, EmailNotification, AuditEvent, ApiKey, DBTaskResult)


def fake_data(*args):
    call_command('fake_data', *args, stdout=StringIO())


def counts():
    return [model.objects.count() for model in MODELS]


class FakeDataTests(TestCase):

    def test_never_on_a_server(self):
        with self.assertRaises(CommandError):
            fake_data()
        self.assertEqual(User.objects.count(), 0)

    @override_settings(DEBUG=True)
    def test_adds_to_every_list_and_removes_only_its_own(self):
        boss = User.objects.create_superuser(username='boss', email='boss@example.com', password='x')
        Note.objects.create(title='Real', created_by=boss)
        Group.objects.create(name='Demo team')
        self.client.force_login(boss, backend='django.contrib.auth.backends.ModelBackend')
        before = counts()
        fake_data()
        for model, old, new in zip(MODELS, before, counts()):
            self.assertGreater(new, old, model)
        self.assertFalse(any(user.has_usable_password() for user in User.objects.exclude(pk=boss.pk)))
        for name in ('dashboard:dashboard', 'accounts:user_list', 'accounts:group_list', 'notes:note_list',
                     'whisper:emailnotification-list', 'audit:event_list', 'admin:api_apikey_changelist',
                     'admin:django_tasks_database_dbtaskresult_changelist', 'core:health_worker'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        with self.assertRaises(CommandError):
            fake_data()
        fake_data('--delete')
        self.assertEqual(counts(), before)
