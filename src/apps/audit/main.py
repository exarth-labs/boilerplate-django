from allauth.account.adapter import get_adapter
from allauth.core import context

from .models import AuditEvent


def label(item):
    """Short text for a record: the email of a user, otherwise its own name."""
    return str(getattr(item, 'email', '') or item)[:254]


def record(action, target='', actor=None, **changes):
    """
    Add a line to the audit log. The person and address come from the current request, if there is one.

    Never pass passwords, codes or other secrets in changes.
    """
    request = context.request
    if actor is None and request is not None:
        actor = getattr(request, 'user', None)
    if actor is not None and not (actor.is_authenticated and actor.pk):
        actor = None
    return AuditEvent.objects.create(
        action=action,
        actor=actor,
        actor_name=label(actor) if actor else '',
        target=label(target) if target else '',
        changes=changes,
        ip=get_adapter().get_client_ip(request) if request is not None else None,
    )
