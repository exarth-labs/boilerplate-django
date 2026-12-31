from django.contrib import admin

from .models import ApiKey


@admin.register(ApiKey)
class ApiKeyAdmin(admin.ModelAdmin):
    """Superusers can see and delete every key. Keys are made only by their owner, on the site."""
    list_display = ('name', 'user', 'prefix', 'created_at', 'expires_at', 'last_used_at')
    search_fields = ('name', 'user__email')
    list_select_related = ('user',)
    exclude = ('digest',)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    has_delete_permission = has_view_permission

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
