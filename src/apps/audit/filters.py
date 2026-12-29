import django_filters
from django.db.models import Q
from django.forms import DateInput, TextInput

from .models import AuditEvent


class AuditEventFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(
        method='find', label='Person', widget=TextInput(attrs={'placeholder': 'Search person or address'}))
    action = django_filters.ChoiceFilter(choices=AuditEvent.Action, label='Action', empty_label='Any action')
    day = django_filters.DateFilter(
        field_name='created_at', lookup_expr='date', label='Day', widget=DateInput(attrs={'type': 'date'}))

    class Meta:
        model = AuditEvent
        fields = ['search', 'action', 'day']

    def find(self, queryset, name, value):
        return queryset.filter(
            Q(actor_name__icontains=value) | Q(target__icontains=value) | Q(ip__startswith=value))
