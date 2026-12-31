"""
Pick the settings with ENVIRONMENT, from .env or the shell: local, server or test.

There is no default, so a server can never start with local settings by accident.
"""
from django.core.exceptions import ImproperlyConfigured

from .base import env

ENVIRONMENT = env('ENVIRONMENT')

if ENVIRONMENT == 'local':
    from .local import *  # noqa: F403
elif ENVIRONMENT == 'server':
    from .server import *  # noqa: F403
elif ENVIRONMENT == 'test':
    from .test import *  # noqa: F403
else:
    raise ImproperlyConfigured(f"ENVIRONMENT must be local, server or test, not {ENVIRONMENT!r}.")
