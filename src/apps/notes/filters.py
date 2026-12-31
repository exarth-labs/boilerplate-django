import django_filters
from django.forms import TextInput

from .models import Note


class NoteFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains', widget=TextInput(attrs={'placeholder': 'Search title'}))

    class Meta:
        model = Note
        fields = ['title']
