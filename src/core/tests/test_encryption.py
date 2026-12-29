from cryptography.fernet import Fernet, InvalidToken
from django.core.exceptions import FieldError
from django.db import connection, models
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.test.utils import isolate_apps

from src.core.encryption import EncryptedTextField, decrypt, encrypt

OLD, NEW = Fernet.generate_key().decode(), Fernet.generate_key().decode()


class EncryptionTests(SimpleTestCase):

    def test_text_is_unreadable_and_comes_back(self):
        token = encrypt('سلام secret')
        self.assertNotIn('secret', token)
        self.assertNotEqual(token, encrypt('سلام secret'))  # the same text never looks the same
        self.assertEqual(decrypt(token), 'سلام secret')

    def test_changed_text_is_refused(self):
        token = encrypt('secret')
        with self.assertRaises(InvalidToken):
            decrypt(token[:-4] + 'AAA=')

    def test_a_new_key_still_opens_old_values(self):
        with override_settings(FIELD_ENCRYPTION_KEYS=[OLD]):
            token = encrypt('secret')
        with override_settings(FIELD_ENCRYPTION_KEYS=[NEW, OLD]):
            self.assertEqual(decrypt(token), 'secret')
            newer = encrypt('secret')
        with override_settings(FIELD_ENCRYPTION_KEYS=[NEW]):
            self.assertEqual(decrypt(newer), 'secret')
            with self.assertRaises(InvalidToken):
                decrypt(token)


class EncryptedFieldTests(TransactionTestCase):  # SQLite cannot make a table inside a transaction

    def drop(self, model):
        with connection.schema_editor() as editor:
            editor.delete_model(model)

    @isolate_apps('src.core')
    def test_field_in_a_model(self):
        class Note(models.Model):
            text = EncryptedTextField(null=True)

            class Meta:
                app_label = 'core'

        with connection.schema_editor() as editor:
            editor.create_model(Note)
        self.addCleanup(self.drop, Note)
        note = Note.objects.create(text='secret')
        empty = Note.objects.create(text=None)
        with connection.cursor() as cursor:
            cursor.execute(f'SELECT text FROM {Note._meta.db_table} WHERE id = %s', [note.pk])
            self.assertNotIn('secret', cursor.fetchone()[0])
        self.assertEqual(Note.objects.get(pk=note.pk).text, 'secret')
        self.assertEqual(Note.objects.get(text__isnull=True), empty)
        with self.assertRaises(FieldError):
            Note.objects.filter(text='secret').exists()
