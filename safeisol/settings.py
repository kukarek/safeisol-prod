import environ
import os
from pathlib import Path
import logging.config
from django.contrib.messages import constants as messages

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables FIRST (needed for logging config)
env = environ.Env()
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# Configure logging
LOGGING_CONFIG_PATH = env.path('LOGGING_CONFIG_PATH', BASE_DIR / 'safeisol' / 'logging.ini')
LOG_FILE = env.str(
    'LOG_FILE',
    str(BASE_DIR / 'logs' / 'django.log') if env.bool('DEBUG', default=False) else '/var/log/django/django.log'
)
LOGS_DIR = Path(LOG_FILE).parent
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Убеждаемся что директория для файла из logging.ini тоже существует
_ini_log_dir = Path('/var/log/django')
_ini_log_dir.mkdir(parents=True, exist_ok=True)

logging.config.fileConfig(
    LOGGING_CONFIG_PATH, disable_existing_loggers=False
)

# Подменяем путь к лог-файлу из env (logging.ini не поддерживает env vars)
import logging
_file_handler = logging.getLogger().handlers
for handler in _file_handler:
    if isinstance(handler, logging.FileHandler) and hasattr(handler, 'baseFilename'):
        handler.close()
        handler.baseFilename = os.path.abspath(LOG_FILE)
        handler.stream = open(LOG_FILE, handler.mode)

logger = logging.getLogger('django')

# Security settings
SECRET_KEY = env('SECRET_KEY', default='placeholder-for-build-purposes')

# Debug mode
DEBUG =  env.bool('DEBUG', default=False)

# Allowed hosts
ALLOWED_HOSTS = env.list('ALLOWED_HOSTS')

# Security settings
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = ['https://safeisol.ru']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'main',
    'rest_framework',
    'django_json_widget',
    'django.contrib.sitemaps',
]

# Middleware configuration
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'main.middleware.CacheControlMiddleware',
    'main.middleware.LogAllRequestsMiddleware',
]

# URL configuration
ROOT_URLCONF = 'safeisol.urls'

# Template configuration
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# WSGI application
WSGI_APPLICATION = 'safeisol.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_NAME'),
        'USER': env('DB_USER'),
        'PASSWORD': env('DB_PASSWORD'),
        'HOST': env('DB_HOST'),
        'PORT': env('DB_PORT'),
        'OPTIONS': {
            'client_encoding': 'UTF8',
        },
        # Переиспользуем соединение с БД между запросами: новый коннект к
        # Postgres на каждый запрос — лишние сетевые round-trip'ы.
        'CONN_MAX_AGE': env.int('DB_CONN_MAX_AGE', default=60),
        'CONN_HEALTH_CHECKS': True,
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'UserAttributeSimilarityValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'MinimumLengthValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'CommonPasswordValidator'
        ),
    },
    {
        'NAME': (
            'django.contrib.auth.password_validation.'
            'NumericPasswordValidator'
        ),
    },
]

# Internationalization
LANGUAGE_CODE = 'ru'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_L10N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
if DEBUG:
    STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
else:
    STATICFILES_DIRS = []

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = 'django.contrib.staticfiles.storage.ManifestStaticFilesStorage'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Message tags mapping to Bootstrap classes
MESSAGE_TAGS = {
    messages.DEBUG: 'alert-secondary',
    messages.INFO: 'alert-info',
    messages.SUCCESS: 'alert-success',
    messages.WARNING: 'alert-warning',
    messages.ERROR: 'alert-danger',
}

# Mail configuration (Yandex SMTP)
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.yandex.ru'
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = env('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL')
DEFAULT_FOR_EMAIL = env('DEFAULT_FOR_EMAIL')

# Celery configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND')
