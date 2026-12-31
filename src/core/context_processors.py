from django.conf import settings

from .bll import get_or_create_application


def application(request):
    return {
        'app': get_or_create_application(),
        'signup_open': settings.ACCOUNT_SIGNUP_ENABLED,
    }
