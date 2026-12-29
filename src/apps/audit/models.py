from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    """Who did what, to whom, and from where. Written by record() in main.py and never changed afterwards."""

    class Action(models.TextChoices):
        LOGIN = 'login', 'Logged in'
        LOGIN_FAILED = 'login_failed', 'Login failed'
        LOGOUT = 'logout', 'Logged out'
        TWO_FACTOR_ON = 'two_factor_on', 'Two-factor added'
        TWO_FACTOR_OFF = 'two_factor_off', 'Two-factor removed'
        PASSWORD = 'password', 'Password changed'
        CREATED = 'created', 'Added'
        CHANGED = 'changed', 'Changed'
        DELETED = 'deleted', 'Deleted'
        ACCESS = 'access', 'Access changed'

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    action = models.CharField(max_length=20, choices=Action, db_index=True)
    # The name stays readable after the user is deleted.
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='+')
    actor_name = models.CharField(max_length=254, blank=True)
    target = models.CharField(max_length=254, blank=True)
    changes = models.JSONField(default=dict)
    ip = models.GenericIPAddressField(null=True)

    class Meta:
        ordering = ['-id']
        default_permissions = ('view',)  # nobody can be given the right to change or delete it
        verbose_name = 'audit event'
        verbose_name_plural = 'audit log'

    def details(self):
        """The changes as short lines: 'is_staff: False → True' or 'added: Editors, Support'."""
        lines = []
        for name, value in self.changes.items():
            if isinstance(value, list):
                value = ', '.join(value) if name in ('added', 'removed') else f'{value[0]} → {value[1]}'
            lines.append(f'{name}: {value}')
        return lines

    def __str__(self):
        return f'{self.actor_name or "Nobody"}: {self.get_action_display()} {self.target}'.strip()
