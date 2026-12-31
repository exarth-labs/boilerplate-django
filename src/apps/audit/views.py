from src.core.mixins import CoreListViewMixin
from src.services.accounts.mixins import StaffMixin

from .filters import AuditEventFilter
from .models import AuditEvent


class AuditEventListView(StaffMixin, CoreListViewMixin):
    model = AuditEvent
    permission_prefix = 'audit'
    filter_class = AuditEventFilter
    paginate_by = 50
