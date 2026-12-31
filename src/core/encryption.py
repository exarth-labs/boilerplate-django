"""Encrypted storage for values that must stay unreadable in a stolen database or backup."""
from cryptography.fernet import Fernet, MultiFernet
from django.conf import settings
from django.core.exceptions import FieldError
from django.db import models


def _cipher():
    # The first key encrypts. Every key decrypts, so an old one can stay until its values are saved again.
    return MultiFernet([Fernet(key) for key in settings.FIELD_ENCRYPTION_KEYS])


def encrypt(text):
    return _cipher().encrypt(text.encode()).decode()


def decrypt(token):
    return _cipher().decrypt(token.encode()).decode()


class EncryptedTextField(models.TextField):
    """Plain text in Python, encrypted in the database. It cannot be searched or sorted by its value."""

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return None if value is None else encrypt(value)

    def from_db_value(self, value, expression, connection):
        return None if value is None else decrypt(value)

    def get_lookup(self, lookup_name):
        if lookup_name != 'isnull':
            raise FieldError(f"{self.name} is encrypted, so it cannot be searched.")
        return super().get_lookup(lookup_name)
