"""`python manage.py test`. Nothing here reads .env."""
from .base import *  # noqa: F403
from .base import LOGGING, env

DEBUG = False
SECRET_KEY = 'test-only-key-that-the-server-settings-never-use'
ALLOWED_HOSTS = ['testserver']

# For example TEST_DATABASE_URL=postgres://user:password@localhost:5432/name
DATABASES = {'default': env.db('TEST_DATABASE_URL', default='sqlite://:memory:')}

MAILERS = {'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}}
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # fast, for tests only
LOGGING['handlers']['console']['level'] = 'ERROR'
