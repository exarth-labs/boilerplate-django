import django_filters
from django.forms import TextInput

from src.apps.whisper.models import EmailNotification, STATUS_CHOICES


class EmailNotificationFilter(django_filters.FilterSet):
    recipient = django_filters.CharFilter(
        lookup_expr='icontains', label='Recipient', widget=TextInput(attrs={'placeholder': 'Search recipient'}))
    status = django_filters.ChoiceFilter(choices=STATUS_CHOICES, label='Status', empty_label='Any status')

    class Meta:
        model = EmailNotification
        fields = ['recipient', 'status']
