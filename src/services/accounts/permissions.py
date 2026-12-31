from django.contrib.auth.models import Permission
from django.db.models import Q


def can_manage_user(actor, target):
    """
    Whether actor may edit, delete or set the password of target.

    Taking over an account gives its power, so staff may only manage users who
    have no permission that they lack themselves. Only superusers manage superusers.
    """
    if actor.is_superuser:
        return True
    if target.is_superuser:
        return False
    # Read from the database: get_all_permissions() is empty for an inactive user,
    # who could be made active again.
    held = Permission.objects.filter(Q(user=target) | Q(group__user=target))
    names = {f'{app}.{code}' for app, code in held.values_list('content_type__app_label', 'codename')}
    return names <= actor.get_all_permissions()


# Apps whose permissions no page of ours checks, or that only superusers may use.
HIDDEN_APPS = ('admin', 'auth', 'contenttypes', 'sessions', 'account', 'socialaccount', 'mfa', 'usersessions',
               'django_tasks_database')


def offered_permissions():
    """The permissions that the group and access pages show. Those forms refuse any other."""
    return Permission.objects.exclude(content_type__app_label__in=HIDDEN_APPS).select_related('content_type')
