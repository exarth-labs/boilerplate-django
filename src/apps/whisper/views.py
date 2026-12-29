from django.shortcuts import redirect, get_object_or_404
from django.views.generic import View

from src.apps.whisper.filters import EmailNotificationFilter
from src.apps.whisper.main import NotificationService
from src.apps.whisper.models import EmailNotification
from src.core.mixins import CoreListViewMixin, CustomPermissionMixin


class EmailNotificationListView(CoreListViewMixin):
    permission_prefix = 'whisper'
    model = EmailNotification
    filter_class = EmailNotificationFilter


class EmailNotificationRetryView(CustomPermissionMixin, View):
    permission_prefix = 'whisper'
    permission_action = 'change'

    def get_permission_name(self):
        return "whisper.change_emailnotification"

    def post(self, request, *args, **kwargs):
        email_notification_id = kwargs.get('pk')
        email_notification = get_object_or_404(EmailNotification, id=email_notification_id)

        notification_service = NotificationService(
            heading=email_notification.subject,
            description=email_notification.body,
            obj=email_notification.content_object,
            retry_id=email_notification.id,
        )

        context = {
            'body': email_notification.body
        }

        # Retry sending the email
        notification_service.send_email_notification_smtp(email_notification.template_name, context,
                                                         email=email_notification.recipient)

        return redirect('whisper:emailnotification-list')
