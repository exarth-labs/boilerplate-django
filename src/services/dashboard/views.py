from django.views.generic import TemplateView

from src.services.accounts.mixins import StaffMixin


class DashboardView(StaffMixin, TemplateView):
    template_name = 'dashboard/dashboard.html'
