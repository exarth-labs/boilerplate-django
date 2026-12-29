import posixpath

from django.conf import settings
from django.http import Http404
from django.views.static import serve

from src.services.accounts.models import User

# The site logo is on the login page and in emails, so it opens without login.
PUBLIC_FOLDERS = ('core/application/images/',)
PROFILE_FOLDER = 'accounts/images/profiles/'


def can_open(user, path):
    """Unknown folders are closed: add a rule here for every new upload folder."""
    if path.startswith(PUBLIC_FOLDERS):
        return True
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if path.startswith(PROFILE_FOLDER):
        return user.has_perm('accounts.view_user') or User.objects.filter(pk=user.pk, profile_image=path).exists()
    return False


def media(request, path):
    # Clean the path first, as serve() does, so "logo/../profiles/x.png" cannot pass as a logo.
    path = posixpath.normpath(path).lstrip('/')
    if not can_open(request.user, path):
        raise Http404
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    if not path.startswith(PUBLIC_FOLDERS):
        response['Cache-Control'] = 'private, no-cache'
    return response
