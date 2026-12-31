"""Your own computer: debug pages, SQLite, and emails printed in the terminal."""
from .base import *  # noqa: F403
from .base import BASE_DIR, INSTALLED_APPS, MIDDLEWARE, env, smtp_mailer

DEBUG = True
SECRET_KEY = 'local-only-key-that-the-server-settings-never-use'
FIELD_ENCRYPTION_KEYS = ['bG9jYWwtb25seS1rZXktbmV2ZXItb24tYS1zZXJ2ZXI=']
MFA_WEBAUTHN_ALLOW_INSECURE_ORIGIN = True  # passkeys without HTTPS, on http://localhost only
SITE_URL = 'http://localhost:8000'
ALLOWED_HOSTS = ['localhost', '127.0.0.1', '[::1]']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {'timeout': 30},
    }
}

# Set EMAIL_HOST in .env to send real emails.
MAILERS = {
    'default': smtp_mailer() if env('EMAIL_HOST', default='') else {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

INSTALLED_APPS = [*INSTALLED_APPS, 'django_browser_reload']
MIDDLEWARE = [*MIDDLEWARE, 'django_browser_reload.middleware.BrowserReloadMiddleware']
