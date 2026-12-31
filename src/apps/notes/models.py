from django.conf import settings
from django.db import models
from django.urls import reverse


class Note(models.Model):
    """The example module. Copy it for a real one, then remove it: see README.md."""

    title = models.CharField(max_length=120)
    text = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, editable=False, on_delete=models.SET_NULL, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('notes:note_detail', args=[self.pk])
