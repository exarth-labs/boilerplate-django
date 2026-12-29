import django_filters
from django.contrib.auth.models import Group
from django.db.models import Q
from django.forms import Select

from .models import User


class UserFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method='find', label='Name or email')
    group = django_filters.ModelChoiceFilter(
        field_name='groups', queryset=Group.objects.order_by('name'), label='Group', empty_label='All groups')
    is_active = django_filters.BooleanFilter(
        label='Status', widget=Select(choices=[('', 'All'), ('true', 'Active'), ('false', 'Inactive')]))

    class Meta:
        model = User
        fields = []

    def find(self, queryset, name, value):
        for word in value.split():
            queryset = queryset.filter(
                Q(username__icontains=word) | Q(email__icontains=word)
                | Q(first_name__icontains=word) | Q(last_name__icontains=word))
        return queryset


class GroupFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr='icontains', label='Name')

    class Meta:
        model = Group
        fields = []
