from django.views.generic import TemplateView

from src.services.accounts.mixins import StaffMixin

from .stats import DAYS, email_stats, user_stats


class DashboardView(StaffMixin, TemplateView):
    template_name = 'dashboard/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['days'] = DAYS
        if user.has_perm('accounts.view_user'):
            context['users'] = user_stats()
        if user.has_perm('whisper.view_emailnotification'):
            context['emails'] = email_stats()
        return context
