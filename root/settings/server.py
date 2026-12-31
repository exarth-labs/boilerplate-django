"""Any server that people can reach. Missing or weak values stop the start."""
from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import MIDDLEWARE, REST_FRAMEWORK, env, smtp_mailer

DEBUG = False

SECRET_KEY = env('SECRET_KEY')
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("SECRET_KEY must be a random value of at least 50 characters.")

FIELD_ENCRYPTION_KEYS = env.list('FIELD_ENCRYPTION_KEYS')
try:
    valid_keys = [Fernet(key) for key in FIELD_ENCRYPTION_KEYS]
except ValueError:
    valid_keys = []
if not valid_keys:
    raise ImproperlyConfigured("FIELD_ENCRYPTION_KEYS must hold one or more Fernet keys.")

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')
if not ALLOWED_HOSTS or '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS must name the hosts of this site.")

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASS'),
        'HOST': env('DB_HOST'),
        'PORT': env.int('DB_PORT', default=5432),
        'CONN_MAX_AGE': 60,
        'CONN_HEALTH_CHECKS': True,
        'OPTIONS': {'connect_timeout': 5},
    }
}

# Shared by all processes, so the login limits count together. `migrate` makes the table.
CACHES = {'default': {'BACKEND': 'django.core.cache.backends.db.DatabaseCache', 'LOCATION': 'django_cache'}}

MAILERS = {'default': smtp_mailer()}

# The address of the site, for links in emails that no visitor's request asked for.
SITE_URL = env('SITE_URL').rstrip('/')
if not SITE_URL.startswith('https://'):
    raise ImproperlyConfigured("SITE_URL must be the address of this site, such as https://example.com.")

# Tasks wait in the database for `python manage.py db_worker`, which must always run beside the site.
TASKS = {'default': {'BACKEND': 'django_tasks_db.DatabaseBackend'}}

""" HTTPS -------------------------------------------------------------------------------------------- """

SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r'^health/']  # a monitor inside the network may use plain HTTP
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'https'
# Browsers remember this, so raise it to 31536000 (a year) only when HTTPS works well.
SECURE_HSTS_SECONDS = env.int('HSTS_SECONDS', default=3600)

# Only behind a proxy that always sets this header itself. Otherwise a visitor can fake it.
if env.bool('BEHIND_PROXY', default=False):
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    # The visitor's address, for the login limits. Without it everyone would share the proxy's address.
    ALLAUTH_TRUSTED_PROXY_COUNT = env.int('PROXY_COUNT', default=1)
    REST_FRAMEWORK = {**REST_FRAMEWORK, 'NUM_PROXIES': ALLAUTH_TRUSTED_PROXY_COUNT}

""" STATIC FILES ------------------------------------------------------------------------------------- """

# WhiteNoise serves the files that collectstatic puts in STATIC_ROOT.
MIDDLEWARE = [MIDDLEWARE[0], 'whitenoise.middleware.WhiteNoiseMiddleware', *MIDDLEWARE[1:]]
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}
