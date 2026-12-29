from allauth.account.models import EmailAddress
from allauth.mfa.models import Authenticator
from allauth.socialaccount.models import SocialAccount, SocialApp, SocialToken
from allauth.usersessions.models import UserSession
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group

from .emails import drop_old_addresses
from .models import User
from .permissions import can_manage_user


@admin.register(User)
class UserCustomAdmin(UserAdmin):
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {
            'fields': ('profile_image', 'first_name', 'last_name', 'email', 'phone_number', 'description')
        }),
        ('Permissions', {
            'fields': ('user_type', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'usable_password', 'password1', 'password2'),
        }),
    )
    list_display = ('username', 'email', 'user_type', 'date_joined', 'is_superuser', 'is_staff', 'is_active')
    list_filter = ('user_type', 'is_active', 'is_superuser', 'is_staff')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and 'email' in form.changed_data:
            drop_old_addresses(obj)

    def get_readonly_fields(self, request, obj=None):
        if obj == request.user:  # nobody can switch off their own account or power
            return (*self.readonly_fields, 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        if request.user.is_superuser:
            return self.readonly_fields
        return (*self.readonly_fields, 'is_staff', 'is_superuser', 'groups', 'user_permissions')

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (obj is None or can_manage_user(request.user, obj))

    def has_delete_permission(self, request, obj=None):
        if obj == request.user:
            return False
        return super().has_delete_permission(request, obj) and (obj is None or can_manage_user(request.user, obj))


class SuperuserOnlyMixin:
    """For records that give access to an account or change what people may do."""

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


# These apps register their own admin pages first. Put the same pages back, for superusers only.
for model in (Group, EmailAddress, Authenticator, UserSession, SocialAccount, SocialApp, SocialToken):
    page = type(admin.site.get_model_admin(model))
    admin.site.unregister(model)
    admin.site.register(model, type(f'SuperuserOnly{page.__name__}', (SuperuserOnlyMixin, page), {}))


admin.site.site_header = "Root Administration"
admin.site.site_title = "Root Admin"
admin.site.index_title = "Root Management"
