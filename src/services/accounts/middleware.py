import time

from allauth.mfa.adapter import get_adapter
from allauth.mfa.models import Authenticator
from allauth.usersessions.internal.usersessionkit import track_activity
from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect

SAVE_EVERY = 60  # seconds


class SessionActivityMiddleware:
    """
    Keeps a session alive while its user is active. After SESSION_COOKIE_AGE without a request it has expired.

    It saves at most once a minute, not on every request as SESSION_SAVE_EVERY_REQUEST does.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and time.time() - request.session.get('active_at', 0) >= SAVE_EVERY:
            request.session['active_at'] = int(time.time())
            track_activity(request, user=request.user, session=request.session)
        return self.get_response(request)


class StaffTwoFactorMiddleware:
    """Staff and superusers can only open the account pages until they set up two-factor login."""

    # The pages needed to set it up, confirm a password, change the email, end other logins or log out.
    OPEN = ('mfa_', 'account_', 'usersessions_')

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        user, match = request.user, request.resolver_match
        if not settings.STAFF_2FA_REQUIRED or not (user.is_staff or user.is_superuser):
            return None
        if match.app_name == 'django_browser_reload' or (
                not match.namespaces and (match.url_name or '').startswith(self.OPEN)):
            return None
        if get_adapter().is_mfa_enabled(user, [Authenticator.Type.TOTP, Authenticator.Type.WEBAUTHN]):
            return None
        messages.warning(request, "Staff accounts need two-factor login. Set it up to continue.")
        return redirect('mfa_index')
