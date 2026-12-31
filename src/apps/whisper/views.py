from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404
from django.views.generic import View

from src.apps.whisper.filters import EmailNotificationFilter
from src.apps.whisper.main import resend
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
        if resend(get_object_or_404(EmailNotification, pk=kwargs['pk']).pk):
            messages.success(request, "The email will be sent again.")
        else:
            messages.info(request, "This email is sent already or still on its way.")
        return redirect('whisper:emailnotification-list')
