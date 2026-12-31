"""
Settings shared by every environment.

local.py, server.py and test.py add what differs. See root/settings/__init__.py.
"""
import os
from pathlib import Path

import environ
from django.contrib.messages import constants as message_constants
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
# Tests must never pick up a real database or mail account from .env.
if os.environ.get('ENVIRONMENT') != 'test':
    env.read_env(BASE_DIR / '.env')

LOGIN_REDIRECT_URL = '/accounts/cross-auth/'
LOGOUT_REDIRECT_URL = '/accounts/cross-auth/'

ROOT_URLCONF = 'root.urls'
AUTH_USER_MODEL = 'accounts.User'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

INSTALLED_APPS = [
    'jazzmin',  # the look of /admin/, before the admin so its templates win

    # DJANGO APPS
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # STARTER APPS
    'crispy_forms',
    'crispy_bootstrap5',
    'django_filters',
    'phonenumber_field',
    'django_tasks_db',
    'rest_framework',

    # WEB APPS
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.mfa',
    'allauth.usersessions',

    # OTHER APPS
    'src.apps.whisper.apps.WhisperConfig',
    'src.apps.audit.apps.AuditConfig',
    'src.apps.api.apps.ApiConfig',
    'src.apps.notes.apps.NotesConfig',  # the example module

    # YOUR APPS
    'src.core.apps.CoreConfig',
    'src.services.accounts.apps.AccountsConfig',
    'src.services.dashboard.apps.DashboardConfig',
    'src.website.apps.WebsiteConfig',
]

MIDDLEWARE = [
    # DJANGO MIDDLEWARES
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # ALLAUTH MIDDLEWARE (required since allauth 0.56+)
    'allauth.account.middleware.AccountMiddleware',

    # YOUR MIDDLEWARES
    'src.services.accounts.middleware.SessionActivityMiddleware',
    'src.services.accounts.middleware.StaffTwoFactorMiddleware',
]

AUTHENTICATION_BACKENDS = (
    # DJANGO BACKENDS
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
    # YOUR BACKENDS
)

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'src.core.context_processors.application'
            ],
        },
    },
]

WSGI_APPLICATION = 'root.wsgi.application'

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

""" SECURITY ----------------------------------------------------------------------------------------- """

# Browsers load only our own files and run no inline code. Add an address here only when a page needs it.
SECURE_CSP = {
    'default-src': [CSP.SELF],
    'img-src': [CSP.SELF, 'data:'],  # Tabler's small icons and the two-factor QR code
    'object-src': [CSP.NONE],
    'base-uri': [CSP.NONE],
    'frame-ancestors': [CSP.NONE],
    'form-action': [CSP.SELF, 'https://accounts.google.com'],  # Google login starts with a form
}

# People are logged out after this long without a request, and when the browser closes.
SESSION_COOKIE_AGE = 60 * env.int('SESSION_IDLE_MINUTES', default=60)

# Staff and superusers must use an authenticator app or a passkey.
STAFF_2FA_REQUIRED = env.bool('STAFF_2FA_REQUIRED', default=True)

""" UI CONFIGURATIONS --------------------------------------------------------------------------------- """

# The main colour of the pages, /admin/ and emails: a name from the list below. Change it only here.
BRAND_COLOR = 'lime'
# Tabler's colours. Yellow is left out, because links and white text are hard to read in it.
BRAND_COLORS = {
    'blue': '#066fd1', 'azure': '#1877bd', 'indigo': '#4263eb', 'purple': '#ae3ec9', 'pink': '#d3306a', 'red': '#d33637',
    'orange': '#c14e00', 'lime': '#4d7f00', 'green': '#008424', 'teal': '#00825d', 'cyan': '#017d90',
}

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# Tabler and Bootstrap call an error "danger".
MESSAGE_TAGS = {message_constants.DEBUG: 'secondary', message_constants.ERROR: 'danger'}

""" INTERNATIONALIZATION ------------------------------------------------------------------------------ """

LANGUAGE_CODE = 'en-us'
TIME_ZONE = env('TIME_ZONE', default='UTC')
USE_I18N = True
USE_TZ = True

""" EMAIL CONFIGURATION ------------------------------------------------------------------------------ """

DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='noreply@example.com')


def smtp_mailer():
    return {
        'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
        'OPTIONS': {
            'host': env('EMAIL_HOST'),
            'port': env.int('EMAIL_PORT', default=587),
            'username': env('EMAIL_HOST_USER', default=''),
            'password': env('EMAIL_HOST_PASSWORD', default=''),
            'use_tls': env.bool('EMAIL_USE_TLS', default=True),
            'timeout': 10,
        },
    }


""" BACKGROUND TASKS --------------------------------------------------------------------------------- """

# Runs a task at once, inside the request. server.py uses a queue and a worker instead.
TASKS = {'default': {'BACKEND': 'django.tasks.backends.immediate.ImmediateBackend'}}

""" API ---------------------------------------------------------------------------------------------- """

# Every address needs a key and the permission of its model, unless its view says otherwise.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['src.apps.api.base.ApiKeyAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['src.apps.api.base.ModelPermissions'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PARSER_CLASSES': ['rest_framework.parsers.JSONParser'],
    'DEFAULT_PAGINATION_CLASS': 'src.apps.api.base.Pages',
    'DEFAULT_FILTER_BACKENDS': ['django_filters.rest_framework.DjangoFilterBackend'],
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.UserRateThrottle'],
    'DEFAULT_THROTTLE_RATES': {'user': '120/min'},
    'NUM_PROXIES': 0,  # server.py sets the real number
}

""" LOGGING ------------------------------------------------------------------------------------------ """

# Everything goes to the console. The server's process manager keeps the log.
LOG_LEVEL = env('LOG_LEVEL', default='INFO')
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'line': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'line'},
    },
    'root': {'handlers': ['console'], 'level': LOG_LEVEL},
    'loggers': {
        'django': {'handlers': ['console'], 'level': LOG_LEVEL, 'propagate': False},
    },
}

""" STATIC CONFIGS --------------------------------------------------------------------------------  """
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static'
]
STATIC_ROOT = BASE_DIR / 'assets'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

""" RESIZER IMAGE ---------------------------------------------------------------------------------  """
DJANGORESIZED_DEFAULT_SIZE = [1920, 1080]
DJANGORESIZED_DEFAULT_QUALITY = 75
DJANGORESIZED_DEFAULT_KEEP_META = False  # photo details can include the GPS location
DJANGORESIZED_DEFAULT_FORCE_FORMAT = 'JPEG'
DJANGORESIZED_DEFAULT_FORMAT_EXTENSIONS = {
    'JPEG': ".jpg",
    'PNG': ".png",
    'GIF': ".gif"
}
DJANGORESIZED_DEFAULT_NORMALIZE_ROTATION = True

""" ALL-AUTH SETUP --------------------------------------------------------------------------------  """
ACCOUNT_SIGNUP_ENABLED = env.bool('SIGNUP_ENABLED', default=False)
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_EMAIL_VERIFICATION = 'mandatory'  # nobody logs in with an address they have not confirmed
ACCOUNT_CHANGE_EMAIL = True  # one address per person: a new one replaces it once confirmed
ACCOUNT_REAUTHENTICATION_REQUIRED = True  # ask for the password again before the email can change
ACCOUNT_EMAIL_NOTIFICATIONS = True  # tell people when their password or email changes
ACCOUNT_LOGIN_BY_CODE_ENABLED = True  # a code by email instead of the password
ACCOUNT_SESSION_REMEMBER = False
# Lockout. Five wrong passwords or codes close one account's login for five minutes. "ip" is for each visitor.
ACCOUNT_RATE_LIMITS = {'login_failed': '10/m/ip,5/5m/key'}
MFA_ADAPTER = 'src.services.accounts.adapters.MFAAdapter'
MFA_SUPPORTED_TYPES = ['totp', 'webauthn', 'recovery_codes']
MFA_PASSKEY_LOGIN_ENABLED = True
MFA_TOTP_TOLERANCE = 1  # also accept the code just before or after, for phones with a wrong clock
USERSESSIONS_TRACK_ACTIVITY = True  # SessionActivityMiddleware does the tracking

JAZZMIN_UI_TWEAKS = {'primary': BRAND_COLORS[BRAND_COLOR]}

# The look of /admin/. All options: https://github.com/farridav/django-jazzmin
JAZZMIN_SETTINGS = {
    'site_title': 'Administration',
    'site_header': 'Administration',
    'site_brand': 'Administration',
    'site_logo': 'img/logo-dark-theme.png',
    'site_logo_classes': '',
    'site_icon': 'img/favicon.png',
    'copyright': 'Exarth',
    'user_avatar': lambda user: user.profile_image.url if user.profile_image else '',
    'topmenu_links': [{'name': 'Back to the site', 'url': 'dashboard:dashboard'}],
    'order_with_respect_to': ['accounts', 'auth', 'notes', 'whisper', 'audit', 'api', 'django_tasks_database', 'core'],
    'dashboard_counts': ['accounts.User', 'auth.Group', 'whisper.EmailNotification', 'audit.AuditEvent'],
    'icons': {
        'account.EmailAddress': 'fas fa-at',
        'accounts.User': 'fas fa-user',
        'api.ApiKey': 'fas fa-code',
        'audit.AuditEvent': 'fas fa-clipboard-list',
        'auth.Group': 'fas fa-users',
        'core.Application': 'fas fa-cog',
        'mfa.Authenticator': 'fas fa-key',
        'notes.Note': 'fas fa-sticky-note',
        'socialaccount.SocialAccount': 'fas fa-share-alt',
        'socialaccount.SocialApp': 'fas fa-plug',
        'socialaccount.SocialToken': 'fas fa-lock',
        'usersessions.UserSession': 'fas fa-laptop',
        'django_tasks_database.DBTaskResult': 'fas fa-tasks',
        'whisper.EmailNotification': 'fas fa-envelope',
    },
}
