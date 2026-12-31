from datetime import timedelta

from django.db import models
from django.db.models import Q
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('sending', 'Sending'),
    ('sent', 'Sent'),
    ('failed', 'Failed'),
    ('retry', 'Waiting to retry'),
]

STUCK_AFTER = timedelta(minutes=15)  # far longer than a send takes, so its worker was stopped


class EmailNotificationQuerySet(models.QuerySet):
    def stopped(self):
        """Not sent, and safe to send again."""
        return self.filter(
            Q(status__in=('failed', 'retry')) | Q(status='sending', updated_at__lt=timezone.now() - STUCK_AFTER))


class EmailNotification(models.Model):
    subject = models.CharField(max_length=255)
    body = models.TextField()
    recipient = models.EmailField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    failed_attempts = models.PositiveIntegerField(default=0)
    html = models.TextField(blank=True)
    error_message = models.TextField(blank=True, null=True)

    # Generic foreign key to relate this model to any other model
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, blank=True, null=True)
    object_id = models.CharField(max_length=36, blank=True, null=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EmailNotificationQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']

    @property
    def can_resend(self):
        return self.status in ('failed', 'retry') or (
            self.status == 'sending' and self.updated_at < timezone.now() - STUCK_AFTER)

    def __str__(self):
        return f"Email to {self.recipient} at {self.updated_at if self.updated_at else 'Not Sent'}"
