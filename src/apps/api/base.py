"""The rules that every API address follows. REST_FRAMEWORK in the settings turns them on for all of them."""
from datetime import timedelta

from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import DjangoModelPermissions

from .models import ApiKey


class ApiKeyAuthentication(BaseAuthentication):
    """`Authorization: Bearer <key>`. A login cookie does not count, so other sites cannot use a visitor's login."""

    def authenticate(self, request):
        scheme, _, text = get_authorization_header(request).decode('latin-1').partition(' ')
        if scheme.lower() != 'bearer':
            return None
        key = ApiKey.find(text.strip())
        if key is None:
            raise AuthenticationFailed('This API key is wrong, expired or switched off.')
        now = timezone.now()
        if key.last_used_at is None or now - key.last_used_at > timedelta(minutes=1):
            ApiKey.objects.filter(pk=key.pk).update(last_used_at=now)
        return key.user, key

    def authenticate_header(self, request):
        return 'Bearer'


class ModelPermissions(DjangoModelPermissions):
    """The same permissions as the pages. Django REST framework itself lets every user read, this does not."""
    perms_map = {
        **DjangoModelPermissions.perms_map,
        **dict.fromkeys(('GET', 'HEAD', 'OPTIONS'), ['%(app_label)s.view_%(model_name)s']),
    }


class Pages(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200
