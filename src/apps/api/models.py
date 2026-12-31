import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.crypto import constant_time_compare


def digest_of(secret):
    # The secret is long and random, so one fast hash is enough. Passwords need a slow one.
    return hashlib.sha256(secret.encode()).hexdigest()


class ApiKey(models.Model):
    """Lets a program act as its owner in the API. The key itself is shown once and never stored."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='api_keys')
    name = models.CharField(max_length=60, help_text='What will use it, for example "Accounting export"')
    prefix = models.CharField(max_length=16, unique=True, editable=False)
    digest = models.CharField(max_length=64, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    last_used_at = models.DateTimeField(null=True, editable=False)

    class Meta:
        ordering = ['-id']
        # One right: have keys. Taking it away also stops the keys a person already has.
        default_permissions = ('add',)
        verbose_name = 'API key'
        verbose_name_plural = 'API keys'

    def __str__(self):
        return self.name

    @classmethod
    def make(cls, user, name, days):
        """Return the new record and the key to show once."""
        prefix, secret = secrets.token_hex(6), secrets.token_urlsafe(32)
        key = cls.objects.create(
            user=user, name=name, prefix=prefix, digest=digest_of(secret),
            expires_at=timezone.now() + timedelta(days=days))
        return key, f'{prefix}.{secret}'

    @classmethod
    def find(cls, text):
        """The record of a key that works now, or None."""
        prefix, _, secret = text.partition('.')
        key = cls.objects.select_related('user').filter(prefix=prefix, expires_at__gt=timezone.now()).first()
        if key and constant_time_compare(key.digest, digest_of(secret)) and key.user.has_perm('api.add_apikey'):
            return key  # has_perm() is False for an inactive user
        return None

    @property
    def expired(self):
        return self.expires_at <= timezone.now()
