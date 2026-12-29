from django.utils.decorators import method_decorator
from django.views.generic import (
    TemplateView
)

from src.services.accounts.decorators import staff_required_decorator


@method_decorator(staff_required_decorator, name='dispatch')
class DashboardView(TemplateView):
    template_name = 'dashboard/dashboard.html'
