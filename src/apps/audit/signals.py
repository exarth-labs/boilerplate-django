"""
What the audit log records. Model signals cover our pages, /admin/ and allauth alike.

QuerySet.update(), bulk_create() and bulk_update() send no signals: call record() yourself after those.
"""
from allauth.account.signals import login_code_rejected
from allauth.mfa.signals import authentication_failed, authenticator_added, authenticator_removed
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.db.models.signals import m2m_changed, post_delete, post_save, pre_save
from django.dispatch import receiver

from .main import label, record
from .models import AuditEvent

Action = AuditEvent.Action
User = get_user_model()

# Fields worth a line. Old and new values are kept, so never add a secret here.
WATCHED = {
    User: ('email', 'username', 'user_type', 'is_active', 'is_staff', 'is_superuser'),
    Group: ('name',),
}


# LOGIN ----------------------------------------------------------------------------------------------------------------

@receiver(user_logged_in)
def logged_in(user, **kwargs):
    record(Action.LOGIN, actor=user)


@receiver(user_logged_out)
def logged_out(user, **kwargs):
    if user is not None:
        record(Action.LOGOUT, actor=user)


@receiver(user_login_failed)
def login_failed(credentials, **kwargs):
    typed = credentials.get('email') or credentials.get('username') or credentials.get('login') or ''
    user = User.objects.filter(email__iexact=typed).first() if typed else None
    # People sometimes type their password in the email box, so an unknown value is not kept.
    record(Action.LOGIN_FAILED, user or 'Unknown account')


@receiver([authentication_failed, login_code_rejected])
def code_failed(user, **kwargs):
    record(Action.LOGIN_FAILED, user, step='code')


@receiver(authenticator_added)
def two_factor_added(user, authenticator, **kwargs):
    record(Action.TWO_FACTOR_ON, user, type=authenticator.get_type_display())


@receiver(authenticator_removed)
def two_factor_removed(user, authenticator, **kwargs):
    record(Action.TWO_FACTOR_OFF, user, type=authenticator.get_type_display())


# USERS AND GROUPS -----------------------------------------------------------------------------------------------------

@receiver(pre_save, sender=User)
@receiver(pre_save, sender=Group)
def remember_old_values(sender, instance, raw, update_fields, **kwargs):
    instance._audit_changes = {}
    fields = [name for name in WATCHED[sender] if update_fields is None or name in update_fields]
    if raw or instance._state.adding or not fields:
        return
    old = sender.objects.filter(pk=instance.pk).values(*fields).first() or {}
    instance._audit_changes = {
        name: [value, getattr(instance, name)] for name, value in old.items() if value != getattr(instance, name)}


@receiver(pre_save, sender=User)
def remember_new_password(instance, raw, **kwargs):
    # Django keeps the typed password here until it is saved. It is empty when login only renews the hash.
    instance._audit_password = not raw and not instance._state.adding and instance._password is not None


@receiver(post_save, sender=User)
@receiver(post_save, sender=Group)
def saved(sender, instance, created, raw, **kwargs):
    if raw:
        return
    kind = sender._meta.verbose_name.lower()
    if created:
        record(Action.CREATED, instance, kind=kind)
    elif instance._audit_changes:
        record(Action.CHANGED, instance, kind=kind, **instance._audit_changes)
    if getattr(instance, '_audit_password', False):
        record(Action.PASSWORD, instance)


@receiver(post_delete, sender=User)
@receiver(post_delete, sender=Group)
def deleted(sender, instance, **kwargs):
    record(Action.DELETED, instance, kind=sender._meta.verbose_name.lower())


@receiver(m2m_changed, sender=User.groups.through)
@receiver(m2m_changed, sender=User.user_permissions.through)
@receiver(m2m_changed, sender=Group.permissions.through)
def access_changed(sender, instance, action, reverse, model, pk_set, **kwargs):
    word = {'post_add': 'added', 'post_remove': 'removed', 'pre_clear': 'removed'}.get(action)
    if word is None:
        return
    items = model.objects.all()
    if pk_set is None:  # clear() removes everything and does not say what
        name = 'user' if model is User else 'group' if reverse else {
            User.groups.through: 'groups', User.user_permissions.through: 'user_permissions',
            Group.permissions.through: 'permissions'}[sender]
        items = items.filter(pk__in=instance.__class__.objects.filter(pk=instance.pk).values(name))
    else:
        items = items.filter(pk__in=pk_set)
    names = sorted(getattr(item, 'codename', None) or label(item) for item in items)
    if names:
        record(Action.ACCESS, instance, **{word: names})
