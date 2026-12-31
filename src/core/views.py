from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import UpdateView

from src.apps.audit.main import record
from src.apps.audit.models import AuditEvent
from src.services.accounts.mixins import SuperUserMixin

from .bll import get_or_create_application
from .forms import ApplicationForm


class SiteSettingsView(SuperUserMixin, SuccessMessageMixin, UpdateView):
    """The site's name, logo and contact details. Keys and passwords stay in .env."""
    form_class = ApplicationForm
    template_name = 'core/site_settings.html'
    success_url = reverse_lazy('core:site_settings')
    success_message = 'The site settings are saved.'

    def get_object(self, queryset=None):
        return get_or_create_application()

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.changed_data:
            record(AuditEvent.Action.CHANGED, 'Site settings', **{
                name: [str(form.initial.get(name) or '-'), str(getattr(self.object, name) or '-')]
                for name in form.changed_data})
        return response
