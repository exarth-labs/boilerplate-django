from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from src.apps.notes.models import Note

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


class NoteTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.editor = User.objects.create_user(username='editor', email='editor@example.com', password='x')
        cls.editor.user_permissions.set(Permission.objects.filter(content_type__app_label='notes'))
        cls.other = User.objects.create_user(username='other', email='other@example.com', password='x')
        cls.note = Note.objects.create(title='First')
        cls.urls = [reverse('notes:note_list'), reverse('notes:note_create'),
                    reverse('notes:note_update', args=[cls.note.pk]), reverse('notes:note_delete', args=[cls.note.pk]),
                    reverse('notes:note_detail', args=[cls.note.pk])]

    def test_only_people_with_the_permission_get_in(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.client.logout()
                self.assertRedirects(self.client.get(url), f"{reverse('account_login')}?next={url}")
                self.client.force_login(self.other, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertIn(self.client.post(url, {'title': 'Changed'}).status_code, (403, 405))
                self.client.force_login(self.editor, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(Note.objects.get().title, 'First')

    def test_add_change_delete(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.client.post(self.urls[1], {'title': 'Second'})
        self.assertEqual(Note.objects.get(title='Second').created_by, self.editor)
        self.client.post(self.urls[2], {'title': 'Changed'})
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, 'Changed')
        self.client.post(self.urls[3])
        self.assertFalse(Note.objects.filter(pk=self.note.pk).exists())

    def test_a_note_needs_a_title(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.assertEqual(self.client.post(self.urls[1], {'title': ''}).status_code, 200)
        self.assertEqual(Note.objects.count(), 1)

    def test_search(self):
        Note.objects.create(title='Other')
        self.client.force_login(self.editor, backend=BACKEND)
        response = self.client.get(self.urls[0], {'title': 'fir'})
        self.assertEqual(list(response.context['object_list']), [self.note])

    def test_more_rows_do_not_mean_more_queries(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.client.get(self.urls[0])  # the first page after a login does extra work
        counts = []
        for _ in range(2):
            with CaptureQueriesContext(connection) as queries:
                self.client.get(self.urls[0])
            counts.append(len(queries))
            Note.objects.bulk_create(Note(title=f'Note {number}', created_by=self.other) for number in range(10))
        self.assertEqual(counts[0], counts[1])
