"""`python manage.py test`. Nothing here reads .env."""
from .base import *  # noqa: F403
from .base import LOGGING, env

DEBUG = False
SECRET_KEY = 'test-only-key-that-the-server-settings-never-use'
FIELD_ENCRYPTION_KEYS = ['dGVzdC1vbmx5LWtleS1uZXZlci1vbi1hLXNlcnZlci4=']
STAFF_2FA_REQUIRED = False  # the tests of this rule switch it on
SITE_URL = 'http://testserver'
ALLOWED_HOSTS = ['testserver']
MAINTENANCE_MODE = False  # also when the site on this computer is closed

# For example TEST_DATABASE_URL=postgres://user:password@localhost:5432/name
DATABASES = {'default': env.db('TEST_DATABASE_URL', default='sqlite://:memory:')}

MAILERS = {'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}}
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # fast, for tests only
LOGGING['handlers']['console']['level'] = 'ERROR'
