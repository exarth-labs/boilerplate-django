from django.conf import settings
from django.db import transaction
from django.template.loader import render_to_string

from src.core.bll import get_or_create_application

from .models import EmailNotification
from .tasks import deliver


def send_email(subject, body, recipients, link='', link_text='Open', template='whisper/email/email.html',
               context=None, obj=None):
    """
    Queue one email for each address and keep it in the email log.

    link is a path from reverse(). Everyone with access to the log can read the text, so never put a password,
    a code or a link that logs someone in here. allauth sends those itself, outside the log.
    """
    subject = ' '.join(subject.split())[:255]
    link = f'{settings.SITE_URL}{link}' if link.startswith('/') else link
    html = render_to_string(template, {
        'app': get_or_create_application(), 'site_url': settings.SITE_URL,
        'subject': subject, 'body': body, 'link': link, 'link_text': link_text, **(context or {}),
    })
    emails = [
        EmailNotification(
            subject=subject, body=f'{body}\n\n{link_text}: {link}' if link else body, html=html,
            recipient=address, content_object=obj)
        for address in dict.fromkeys(recipients)
    ]
    # Together, so an email never waits in the log without a task that sends it.
    with transaction.atomic():
        for email in emails:
            email.save()
            deliver.enqueue(email.pk)
    return emails


def resend(email_id):
    """Queue a failed email again. False if it is sent already or still on its way."""
    with transaction.atomic():
        if not EmailNotification.objects.stopped().filter(pk=email_id).update(status='pending', failed_attempts=0):
            return False
        deliver.enqueue(email_id)
    return True
