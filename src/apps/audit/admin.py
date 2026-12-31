from django.contrib import admin

from .models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    """Read only, also for superusers."""
    list_display = ('created_at', 'actor_name', 'action', 'target', 'ip')
    list_filter = ('action', 'created_at')
    search_fields = ('actor_name', 'target')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
